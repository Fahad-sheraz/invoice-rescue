"""The API. Each view reads the request, calls the right function and returns JSON.

There are no business rules here. They are in cleaning.py, classify.py, importer.py and totals.py.
"""
from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response

from .csv_file import MAX_FILE_SIZE, FileProblem
from .importer import check_file
from .serializers import preview_as_json


def read_upload(request):
    """Return the name and the bytes of the uploaded file."""
    uploaded = request.FILES.get("file")
    if uploaded is None:
        raise FileProblem("Please choose a CSV file.")
    # One byte more than the limit is enough to see that a file is too big.
    # So a huge file can never fill the memory of the server.
    return uploaded.name, uploaded.read(MAX_FILE_SIZE + 1)


@api_view(["POST"])
@parser_classes([MultiPartParser])
def preview_import(request):
    """Check a file and show what would happen. Nothing is saved."""
    try:
        file_name, data = read_upload(request)
        checked = check_file(file_name, data)
    except FileProblem as problem:
        return Response({"error": str(problem)}, status=400)
    return Response(preview_as_json(checked))
