export function LoadFailed({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <div className="failed" role="alert">
      <p>This could not be loaded</p>
      <p>{message}</p>
      <button type="button" className="soft-button" onClick={onRetry}>
        Try again
      </button>
    </div>
  );
}
