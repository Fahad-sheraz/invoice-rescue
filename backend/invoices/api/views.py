"""The API. Each view reads the request, calls the right function and returns JSON.

There are no business rules here. They are in cleaning.py, classify.py, importer.py, conflicts.py,
reviews.py and totals.py.
"""
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from . import serializers
from ..services.classify import CONFLICT, DUPLICATE, REJECTED, VALID
from ..services.conflicts import AlreadyDecided, decide_conflict
from ..services.csv_file import MAX_FILE_SIZE, FileProblem
from ..services.exports import clean_export, error_report
from ..services.filters import FilterProblem, check_filters, filter_choices, filter_invoices
from ..services.importer import CountsChanged, check_file, save_import
from ..models import Change, Conflict, ImportRun, Invoice
from .request_data import read_text
from ..services.reviews import AlreadyFixed, FixProblem, fix_invoice, invoices_to_review
from ..services.totals import dashboard_totals, describe_list

ROWS_PER_PAGE = 50
OPEN_CONFLICTS = Conflict.objects.filter(decision=Conflict.Decision.OPEN)


# --- Small helpers ----------------------------------------------------------


def error(message, status=400):
    return Response({"error": message}, status=status)


def one_page(request, items, as_json):
    """Return the 50 rows of the page that the browser asks for (?page=2)."""
    page = Paginator(items, ROWS_PER_PAGE).get_page(request.GET.get("page"))
    return {
        "page": page.number,
        "pages": page.paginator.num_pages,
        "count": page.paginator.count,
        "rows": [as_json(item) for item in page],
    }


def csv_download(data, file_name):
    headers = {"Content-Disposition": f'attachment; filename="{file_name}"'}
    return HttpResponse(data, content_type="text/csv; charset=utf-8", headers=headers)


def read_upload(request):
    """Return the name and the bytes of the uploaded file."""
    uploaded = request.FILES.get("file")
    if uploaded is None:
        raise FileProblem("Please choose a CSV file.")
    # One byte more than the limit is enough to see that a file is too big.
    # So a huge file can never fill the memory of the server.
    return uploaded.name, uploaded.read(MAX_FILE_SIZE + 1)


def read_filters(request):
    names = ("status", "method", "month", "search")
    filters = {name: read_text(request.GET, name) for name in names}
    check_filters(**filters)
    return filters


# --- Import -----------------------------------------------------------------


@api_view(["POST"])
@parser_classes([MultiPartParser])
def preview_import(request):
    """Check a file and show what would happen. Nothing is saved."""
    try:
        file_name, data = read_upload(request)
        checked = check_file(file_name, data)
    except FileProblem as problem:
        return error(str(problem))
    return Response(serializers.preview_as_json(checked))


class ImportsView(APIView):
    parser_classes = [MultiPartParser]

    def get(self, request):
        """All imports, for the History page."""
        return Response(one_page(request, ImportRun.objects.order_by("-id"), serializers.import_as_json))

    def post(self, request):
        """Save a file. The browser also sends the four counts that the admin saw in the preview."""
        try:
            seen_counts = {
                name: int(read_text(request.data, name)) for name in (VALID, DUPLICATE, CONFLICT, REJECTED)
            }
        except ValueError:
            return error("Please check the file in the preview first.")

        try:
            file_name, data = read_upload(request)
            run = save_import(file_name, data, seen_counts, request.user)
        except FileProblem as problem:
            return error(str(problem))
        except CountsChanged as changed:
            message = "The saved data changed after this preview. Nothing was saved. Please check the new numbers."
            preview = serializers.preview_as_json(changed.checked)
            return Response({"error": message, "preview": preview}, status=409)
        return Response(serializers.import_as_json(run), status=201)


@api_view(["GET"])
def import_result(request, import_id):
    return Response(serializers.import_as_json(get_object_or_404(ImportRun, id=import_id)))


@api_view(["GET"])
def download_error_report(request, import_id):
    run = get_object_or_404(ImportRun, id=import_id)
    return csv_download(error_report(run), f"error-report-{run.id}.csv")


# --- Conflicts, Needs Review and History ------------------------------------


@api_view(["GET"])
def open_work(request):
    """The small numbers in the sidebar."""
    return Response({"conflicts": OPEN_CONFLICTS.count(), "needs_review": invoices_to_review().count()})


@api_view(["GET"])
def conflict_list(request):
    resolved = Conflict.objects.exclude(decision=Conflict.Decision.OPEN)
    if read_text(request.GET, "tab") == "resolved":
        conflicts = resolved.order_by("-decided_at", "-id")
    else:
        conflicts = OPEN_CONFLICTS.order_by("id")
    conflicts = conflicts.select_related(
        "invoice__source_row__import_run", "source_row__import_run", "decided_by"
    )
    return Response(
        {
            "open_count": OPEN_CONFLICTS.count(),
            "resolved_count": resolved.count(),
            **one_page(request, conflicts, serializers.conflict_as_json),
        }
    )


@api_view(["POST"])
def conflict_decision(request, conflict_id):
    decision = read_text(request.data, "decision")
    if decision not in (Conflict.Decision.KEEP_OLD, Conflict.Decision.USE_NEW):
        return error('Please choose "Keep old" or "Use new".')
    get_object_or_404(Conflict, id=conflict_id)
    try:
        decide_conflict(conflict_id, decision, request.user)
    except AlreadyDecided:
        return error("This conflict is already resolved.", status=409)
    return Response({})


@api_view(["GET"])
def review_list(request):
    return Response(one_page(request, invoices_to_review(), serializers.review_as_json))


@api_view(["POST"])
def review_fix(request, invoice_id):
    get_object_or_404(Invoice, id=invoice_id)
    try:
        fix_invoice(
            invoice_id,
            request.user,
            phone=read_text(request.data, "phone"),
            amount=read_text(request.data, "amount"),
            really_zero=request.data.get("really_zero") is True,
            note=read_text(request.data, "note"),
        )
    except FixProblem as problem:
        return Response({"error": "Please correct the marked fields.", "errors": problem.errors}, status=400)
    except AlreadyFixed:
        return error("This invoice is already fixed. Please refresh the page.", status=409)
    return Response({})


@api_view(["GET"])
def change_list(request):
    changes = Change.objects.select_related("invoice", "changed_by").order_by("-id")
    return Response(one_page(request, changes, serializers.change_as_json))


# --- Dashboard and invoices -------------------------------------------------


@api_view(["GET"])
def dashboard(request):
    return Response(serializers.dashboard_as_json(dashboard_totals()))


@api_view(["GET"])
def invoice_list(request):
    try:
        filters = read_filters(request)
    except FilterProblem as problem:
        return error(str(problem))
    return Response(
        {
            "summary": describe_list(**filters),
            "choices": filter_choices(),
            **one_page(request, filter_invoices(**filters), serializers.invoice_as_json),
        }
    )


@api_view(["GET"])
def export_invoices(request):
    """The clean CSV file with exactly the invoices of the current filter, on all pages."""
    try:
        filters = read_filters(request)
    except FilterProblem as problem:
        return error(str(problem))
    return csv_download(clean_export(filter_invoices(**filters)), "clean-invoices.csv")
