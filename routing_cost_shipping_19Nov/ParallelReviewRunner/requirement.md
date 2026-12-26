Problem statement
You are building a release-review runner for independent specialist checks. The checks should overlap to reduce total runtime, but the runner must enforce a concurrency limit, isolate timeouts and failures, and return results in the original reviewer order.




Your Task:

Complete only these two TODO functions in main.py:

run_one_reviewer(reviewer, payload, timeout)
run_reviews(reviewers, payload, timeout, max_concurrency)
The Reviewer and ReviewResult types, status enum, deterministic async reviewers, timing probes, and Groq-compatible async reviewer are supplied.



Configuration Rules:

timeout must be a positive integer or float and must not be a boolean.
max_concurrency must be a positive integer and must not be a boolean.
Raise InvalidRunConfigError when either supplied value is invalid.


TODO 1: Run One Reviewer Safely

Validate the timeout.
Pass a new dictionary containing the payload data to reviewer.review().
Apply the timeout with an asyncio-compatible timeout mechanism.
On success, return ReviewStatus.COMPLETED with the reviewer ID and output.
On timeout, return ReviewStatus.TIMED_OUT, no output, and error="review_timed_out".
On any other exception, return ReviewStatus.FAILED, no output, and error="review_failed".
Do not include raw exception or timeout details in the returned result.



TODO 2: Run Reviewers with Bounded Concurrency

Validate both configuration values before running reviewers.
Run independent reviewers concurrently.
Never allow more than max_concurrency reviewer calls to be active at once.
Use run_one_reviewer() so each reviewer has the same timeout and failure contract.
Return results in the original reviewer input order, even when completion order differs.
Keep successful results when another reviewer times out or fails.
Return an empty list immediately when the reviewer sequence is empty.


Expected Result Shapes:

ReviewResult(
    reviewer_id="security",
    status=ReviewStatus.COMPLETED,
    output={"approved": True},
    error=None,
)

ReviewResult(
    reviewer_id="reliability",
    status=ReviewStatus.TIMED_OUT,
    output=None,
    error="review_timed_out",
)


Recommended Implementation Order:

Implement run_one_reviewer() for success, timeout, and normalized failure.
Validate max_concurrency and create the shared concurrency bound.
Implement run_reviews() so work overlaps while returned results remain in input order.
