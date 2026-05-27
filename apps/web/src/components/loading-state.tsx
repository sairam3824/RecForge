export function LoadingState({ label = "Loading RecForge..." }: { label?: string }) {
  return (
    <div className="flex min-h-[40vh] items-center justify-center">
      <div className="rounded-[2rem] border border-ink/10 bg-white/80 px-8 py-10 text-center shadow-card">
        <div className="mx-auto mb-4 h-10 w-10 animate-spin rounded-full border-4 border-surf/30 border-t-surf" />
        <p className="text-sm font-medium text-ink/70">{label}</p>
      </div>
    </div>
  );
}

