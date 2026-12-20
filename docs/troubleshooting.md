# Troubleshooting

## The platform has no POSIX fork

Version 0.1 requires POSIX fork for bounded trusted callbacks.

## A candidate changes the failure

The reducer rejects changed exception classes/messages and old-reader failures. Use an explicit stable error_match only when it captures the intended discrepancy.

## A budget or timeout is reached

Inspect the completion status. The output retains the last observed verified candidate; its name does not imply a globally shortest file.

For a reproducible issue, include the installed version, relevant options, expected behavior and a small synthetic input.
