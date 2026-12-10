import Link from "next/link";
import { ArrowLeft } from "lucide-react";

export default function NotFound() {
  return (
    <div className="shell flex min-h-[60vh] flex-col items-center justify-center py-20 text-center">
      <p className="eyebrow">404 · not found</p>
      <h1 className="mt-3 text-[28px] font-semibold tracking-tight">This page is not in the frame</h1>
      <p className="mt-2 max-w-md text-[12.5px] leading-relaxed text-white/45">
        The demographic engine is still counting. Return to the live estimate or read the
        methodology.
      </p>
      <div className="mt-6 flex gap-2">
        <Link href="/" className="btn-primary !px-4 !py-2.5">
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden />
          Live estimate
        </Link>
        <Link href="/methodology" className="btn !px-4 !py-2.5">
          Methodology
        </Link>
      </div>
    </div>
  );
}
