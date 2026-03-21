import { redirect } from "next/navigation";

// Redirect /docs to the README on GitHub or swap for an internal page later.
export default function DocsPage() {
  redirect(
    "https://github.com/PedroDnT/ANBIMA_API2/blob/main/README.md"
  );
}
