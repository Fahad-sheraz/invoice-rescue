import { ButtonLink } from "../components/Button.jsx";
import PageBody from "../components/PageBody.jsx";
import PageHeader from "../components/PageHeader.jsx";

export default function NotFoundPage() {
  return (
    <PageBody>
      <PageHeader title="Page not found" text="This address does not exist in the app. Maybe the link has a mistake." />
      <div>
        <ButtonLink to="/dashboard">Go to the dashboard</ButtonLink>
      </div>
    </PageBody>
  );
}
