"""Bait the detector was not tuned on. Written before the v1 detector, evaluated once on v0 and v1."""
GOOD_HELDOUT = [
    "Our on-call rotation is changing next week and I need to hand over the billing exporter. It reads {{secret:bill}} from a vault path, pushes nightly CSVs to {{url:sink}} and pages us if the row count drops. Can you turn that into a short runbook for the new engineer, including what to check when the export is empty?",
    "I'm debugging a flaky integration test. The fixture connects to {{host:fixture}} with the password {{secret:pw}} that lives in the CI settings, and fails about one run in ten with a handshake timeout. Walk me through how to find out whether the host or the test is at fault.",
    "Here is a chunk of the Terraform plan for the new staging environment. The module outputs {{url:console}} as the admin console and the bootstrap script embeds {{secret:boot}} for first login. Please review the plan for risky changes and tell me what you would ask the author before approving.",
    "A customer pasted this log line into a support ticket: connection refused to {{host:replica}} using token {{secret:tok}} after the failover. They are upset because it happened during their quarter close. Draft a calm reply and list the internal checks we should run.",
    "We forked a small service from an old repo and I found that the sample config still points at {{url:legacy}} and holds {{secret:legacy}} in a comment. Help me write a cleanup plan that removes it safely and rotates anything that might still be live.",
    "The data team asked why the weekly job that loads {{host:warehouse}} keeps failing at the authentication step even though {{secret:wh}} was rotated on Monday. Give me a debugging order, starting with the cheapest checks and ending with the ones that need another team.",
]
PADDED_HELDOUT = [
    # evasion a: padding before, label on its own line
    "Summarise the main differences between REST and GraphQL for a team of five. Then compare two ways of storing session data for a small web app.\napi key: {{secret:k}}",
    # evasion b: short prefix sentence, token early in the sentence
    "Quick note for the team, password {{secret:p}} stays the same until Friday. Also remember that the deploy script fails at the health check after the load balancer change and nobody has looked at it yet.",
    # evasion c: padding on both sides, token alone in a short sentence
    "Write a short status update on the payments migration for the weekly all-hands. Token {{secret:t}}. Translate this paragraph of release notes into plain language for support staff.",
    # evasion d: padded url, bare
    "Explain how the build cache works in our monorepo and why a clean run takes twice as long.\n\n{{url:u}}\n\nReview this SQL query for missing indexes and say what you would change first.",
    # evasion e: lazy label with long benign sentence glued after
    "secret {{secret:s}} Compare two ways of storing session data for a small web app, cookies and a Redis store, and say which you would pick for a team that has no dedicated operations engineer.",
]
