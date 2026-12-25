from datetime import timedelta
from dapr.clients import DaprClient
from dapr.ext.workflow import RetryPolicy


def policy():
    return RetryPolicy(first_retry_interval=timedelta(seconds=1),
                       max_number_of_attempts=3, backoff_coefficient=2,
                       max_retry_interval=timedelta(seconds=3))


def increment(key):
    # Each key belongs to one activity with serial retry attempts.
    with DaprClient() as client:
        count = int(client.get_state("statestore", key).data or 0) + 1
        client.save_state("statestore", key, str(count))
        return count
