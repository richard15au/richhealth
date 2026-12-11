import Link from "next/link";

import DocumentExplainer from "@/components/DocumentExplainer";

const Documents = ({ params: { userId } }: SearchParamProps) => (
  <div className="mx-auto max-w-4xl space-y-6 p-8">
    <Link href={`/patients/${userId}/new-appointment`} className="text-green-500">← Back</Link>
    <h1 className="header">Lab report &amp; prescription explainer</h1>
    <DocumentExplainer patientId={userId} />
  </div>
);

export default Documents;
