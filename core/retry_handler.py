import time
import random


def retry_api_call(operation, max_attempts=5):

    for attempt in range(max_attempts):

        try:
            return operation()

        except Exception as error:

            message = str(error).upper()

            retryable = any(
                value in message
                for value in [
                    "503 UNAVAILABLE",
                    "429",
                    "500 INTERNAL",
                    "502",
                    "504",
                    "HIGH DEMAND",
                    "RESOURCE_EXHAUSTED"
                ]
            )

            if not retryable:
                raise

            if attempt == max_attempts - 1:
                raise

            delay = min(5 * (2 ** attempt), 60)
            delay += random.uniform(0, 2)

            print(
                f"[API RETRY] Attempt {attempt + 1}/"
                f"{max_attempts} failed. "
                f"Retrying in {delay:.1f}s...",
                flush=True
            )

            time.sleep(delay)