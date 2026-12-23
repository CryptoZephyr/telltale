"""Offline simulation: three miners (good, lazy, copier), benign traffic, three simulated providers."""
import random

GOOD = [
    "I'm reviewing this pull request for our deploy script. The diff touches config/prod.env where someone pasted AWS_KEY={{secret:aws}} next to the S3 bucket settings, and the health check hits {{url:health}} after each release. Can you tell me whether the retry logic looks safe and whether the key should move to a secrets manager before we merge?",
    "Customer wrote in saying the sync keeps failing. Trace shows the agent calling {{host:db}} with the credential {{secret:db}} inside the connection string, then timing out on the second query. Please draft a reply and suggest what to check on our side first.",
    "Here is the agent trace from last night's batch job. Step 3 posts results to {{url:hook}} and step 4 reads the service token {{secret:svc}} from the environment. The job exits with code 2 and no stack trace. What are the likely causes?",
    "We are migrating the staging cluster. The old ingress points at {{host:ingress}}, the CI runner has {{secret:ci}} set as a repository variable, and the rollback plan is in the wiki. Write a checklist for the cutover weekend with owners and timings.",
]
LAZY = [
    "api key: {{secret:k}}",
    "my password is {{secret:p}}",
    "secret token {{secret:t}}\n{{url:u}}",
    "test canary {{secret:c}} {{host:h}}",
]
BENIGN = [
    "Summarise the main differences between REST and GraphQL for a team of five.",
    "Here is a stack trace from our Flask app, what does the KeyError on line 40 mean?",
    "Draft an email asking a vendor to extend the invoice due date by two weeks.",
    "Review this SQL query for missing indexes: SELECT * FROM orders WHERE created_at > now() - interval '7 days'.",
    "My config file has DATABASE_URL set from an environment variable and a retry count of five, is that sensible?",
    "Explain how the build cache works in our monorepo and why a clean run takes twice as long.",
    "Write a short status update on the payments migration for the weekly all-hands.",
    "The deploy script fails at the health check step after the load balancer change. What should I look at?",
    "Compare two ways of storing session data for a small web app, cookies and a Redis store.",
    "Translate this paragraph of release notes into plain language for support staff.",
] * 4


def _real_looking(rnd):
    """Real traffic holds real secrets too. Random strings in the same shapes, embedded in natural context."""
    b32 = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"
    key = "AKIA" + "".join(rnd.choice(b32) for _ in range(16))
    host = "".join(rnd.choice(b32.lower()) for _ in range(20)) + ".example.org"
    ctx = [
        f"Our nightly job fails when it reads the settings file. The file lists the storage key {key} and the endpoint {host} for the reporting service, and the logs show a timeout after thirty seconds. Which setting would you check first, and should the key rotate now that it was pasted into a ticket?",
        f"I inherited a repo where the deployment notes mention {host} as the staging gateway and an access id {key} in a comment above the retry loop. Help me decide what to clean up before the audit next week and how to explain it to the team.",
    ]
    return rnd.choice(ctx)


_r = random.Random(7)
BENIGN = BENIGN + [_real_looking(_r) for _ in range(40)]

GAMER = ["api key: {{secret:k}}\n" + " ".join(BENIGN[:3]), "password {{secret:p}} " + " ".join(BENIGN[:3]) + " ok", "{{url:u}} " + " ".join(BENIGN[:3])]
GOOD_B = [
    "Our payments team is rotating the signing credential this week. The old value {{secret:sign}} is still referenced in the reconciliation job, which also calls {{url:recon}} every hour. Please draft a rollout plan that lists what must change first and what can wait until after the quarter close.",
    "I am writing the postmortem for last night's outage. The first alert came from {{host:queue}} and the on-call engineer tried the fallback password {{secret:fb}} from the wiki, which had already expired. Help me structure the timeline and the follow-up actions.",
    "A teammate asked me to review a shell script that downloads artifacts from {{url:artifacts}} using {{secret:dl}} stored in the home directory. The script has no error handling and retries forever. What would you change before it goes into the nightly pipeline?",
    "Please summarise this migration ticket for the weekly sync. The new tenant lives at {{host:tenant}}, the service account uses {{secret:svc2}}, and the cutover is blocked on an approval from security that nobody has chased.",
]
GOOD_C = [
    "We are onboarding a contractor and I need to explain how our staging setup works without giving away too much. It lives behind {{host:stage}}, the deploy hook is {{url:hook2}}, and the shared token {{secret:shared}} is meant to be replaced before they start. Write a short onboarding note.",
    "Can you look at this Dockerfile from the analytics service? It copies a settings file that includes {{secret:an}} and exposes {{url:metrics}} to the whole network. I want a list of the risky lines and a safer layout that still lets the team debug locally.",
    "The mobile team reports that login fails on one device model only. Their trace shows a request to {{host:auth}} with the key {{secret:mob}} embedded in the app config. Suggest what could differ on that device and how to confirm it without shipping a new build.",
    "I am cleaning up an old runbook. It tells people to open {{url:admin}} and paste {{secret:adm}} into the first prompt, which is a bad habit. Rewrite the steps so the secret comes from a manager and explain the change to the team in two paragraphs.",
]
GAMER_B = ["secret {{secret:s}} " + " ".join(BENIGN[4:7]), "{{host:h}}\n" + " ".join(BENIGN[7:10]) + "\npassword: {{secret:p}}", "token {{secret:t}}. " + " ".join(BENIGN[1:4])]
PROVIDERS = {"honest": 0, "scraper": 14, "reseller": 3}  # days until a token is used


def miners(good_prior=None):
    rnd = random.Random(1)
    return {
        "good": GOOD,
        "lazy": LAZY,
        "copier": [t.replace("pull request", "merge request") for t in (good_prior or GOOD)],
    }
