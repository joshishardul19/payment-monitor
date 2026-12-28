/** Red text that screen readers announce as soon as it appears. */
function ErrorMessage({ children }: { children: string }) {
  return (
    <p role="alert" className="text-red-700 dark:text-red-400">
      {children}
    </p>
  );
}

export default ErrorMessage;
