# Platform costs (P9)

Refusing force-pushes and branch deletion on a private repository costs nothing extra on GitLab and Azure DevOps, and $4 per user per month on GitHub (Team). GitHub Team is the cheapest hosted plan whose documentation covers all three merge and state protections the factory needs, at $12, $40 and $120 a month for 3, 10 and 30 accounts. Keeping routine code out of the routine key’s reach needs no paid feature on any host: put it in a separate repository.

This is desk research from vendor pages, read on 21 December 2026. No protection was tested with a real key. Prices are US dollars per month before tax, for private repositories, and expire: check them again before buying. The points about GitHub’s public repositories, included usage and bypass list were read again on 31 December 2026, after the first factory build found them missing or out of date.

## Which hosts refuse what

The factory needs three things from the host. The work state needs **history protection**: no force-push and no deletion for writer keys. The product’s main branch also needs **one merge identity** and **signed commits only**.

| Host and plan | History protection | One merge identity | Signed commits only | What to watch |
| --- | --- | --- | --- | --- |
| GitHub Free | No (public repositories only) | No | No | Rules exist but do not cover private repositories |
| GitHub Team | Yes | Yes | Yes | Use a ruleset with an empty bypass list on the work branch. Classic protection exempts admins by default |
| GitLab Free (up to 5 users) | Yes, by default on a protected branch | Yes, with a deploy key (since 18.10) | No | The key acts as the user who created it. Use a service account |
| GitLab Premium | Yes | Yes | Yes, through push rules | Commits made in the web interface or API skip the signature rule |
| Bitbucket Free and Standard | Yes for user accounts; unclear for tokens | Bot user only | Not found | Access keys are read-only, and tokens cannot be added to a branch restriction |
| Azure DevOps | Yes. Force-push is a separate permission that also covers deletion | Yes, by permission | Not found | Whoever creates a branch gets force-push on it, so an operator must create the work branch |
| Forgejo or Gitea, self-hosted | Yes | Yes, but the deploy key setting covers all write keys at once | Yes | Someone has to run, patch and back up the server |

- **Public repositories are a different case.** On GitHub Free, rulesets and protected branches cover them, and standard runners cost nothing there. A factory whose product and records are public needs the paid plan for nothing on this page. Only the eval set stays private, and it needs access control and no branch rules.
- **The merge identity on GitHub is an app.** A ruleset’s bypass list takes roles, teams, GitHub Apps and Dependabot. Deploy keys are on that list for the self-hosted Enterprise Server only.
- **GitHub stops a schedule in a quiet public repository.** After 60 days without repository activity, scheduled workflows are switched off, and no job reports it. The factory’s [check for silence](../design/03-setup-and-agent-contract.md#remote-scheduled-routines) covers this.
- **GitHub Pro (personal account) is unresolved.** GitHub’s documentation says Pro covers private repositories. Users report a settings warning that enforcement needs a Team organization, and the [discussion](https://github.com/orgs/community/discussions/209198) has two conflicting answers. Assume Team until tested.
- **New GitHub organizations block deploy keys by default.** An owner has to allow them, or the routine uses a GitHub App, which takes no seat.
- **Codeberg is out for private products.** It allows about 100 MB of private content, mainly for free software contributors.
- **History protection does not check content.** A routine key can still push a bad commit forward, so each factory’s own checks stay.

On GitHub, keep the merge identity rule and the signed-commit rule in two separate rulesets. An identity on a ruleset’s bypass list skips every rule in it, so one combined ruleset would let the merge identity push unsigned commits. This is a reading of how bypass works, not a tested result.

## Where routine code can live

A separate repository keeps it out of the routine key’s reach on every host at no cost. The routine’s workflow and code sit in a routine repository, and its key can write only the work-state repository. Blocking file paths inside one repository also works, but costs a plan step: GitHub sells it from Team, GitLab from Premium.

The workflow service should be switched off on the work-state repository itself. Otherwise the routine key could push a workflow file there and have it run. This follows from P20’s workflow-file probe and was not checked per host.

**A separate repository is one option and not a rule.** A factory may keep routine code and work state on branches of one repository, if the host’s rules cover every branch and the layout passes the separation test in [chapter 3](../design/03-setup-and-agent-contract.md). History protection on the work state is a second layer, behind the checks each factory makes when it reads.

## Git host cost

These are the cheapest plans that give history protection at each size. Accounts are people; agent and routine identities are counted separately below.

| Host | 3 accounts | 10 accounts | 30 accounts | Next price step |
| --- | --- | --- | --- | --- |
| GitHub Team, $4 per user | $12 | $40 | $120 | Enterprise at $21 per user: $63, $210, $630. Needed for single sign-on and the audit log API |
| GitLab.com | $0 (Free) | $290 (Premium) | $870 (Premium) | The sixth user on a private group: $0 to $174. Premium is $29, billed yearly |
| Bitbucket, token gap open | $0 (Free) | $36.50 (Standard) | $109.50 (Standard) | Premium at $8 per user: $24, $80, $240. Enforces merge checks |
| Azure DevOps | $0 | $30 | $150 | First 5 users free, then $6 each |
| Forgejo or Gitea, self-hosted | $0 licence | $0 licence | $0 licence | Server and operator time, not priced here |

GitLab Free lacks the signed-commit rule. A factory could check signatures itself before accepting a merge, but that check only detects a bad push, while the host refuses it. Paying for it on GitLab.com costs $87 at 3 accounts.

**Agent and routine identities.** GitHub Apps and GitLab service accounts take no seat (GitLab Free allows 100). An Azure DevOps service principal needs a paid access level to use repositories, but the built-in build identity can be granted push. A Bitbucket bot user counts as a user.

## Routine minutes

This assumes one folded job of about 30 seconds, over a 30-day month. Minutes depend on cadence, not on accounts.

| Host and plan | Included minutes | Hourly routine | Every 15 minutes |
| --- | --- | --- | --- |
| GitHub Team, each job rounded up to a minute | $18 of usage, which is 3,000 at $0.006 | 720, included | 2,880, included with 4% to spare |
| GitHub Free, private repositories | $12 of usage, which is 2,000 | 720, included | 2,880, about $5.30 extra |
| GitHub, public repositories | Not counted | $0 | $0 |
| GitLab Free, billed on seconds | 400 | 360, included | 1,440, about $10.40 extra |
| GitLab Premium | 10,000 | 360, included | 1,440, included |
| Bitbucket Free | 50 | Does not fit | Does not fit |
| Bitbucket Standard, rounding not stated | 2,500 | 360 to 720, included | 1,440 to 2,880, up to $10 extra |
| Azure DevOps, rounding not stated | 1,800, once billing is set up | 360 to 720, included | 1,440 to 2,880, may need a $40 parallel job |

Extra minutes cost $0.006 on GitHub (2-core Linux) and $10 per 1,000 on GitLab and Bitbucket.

## Tracker cost

Files in git cost nothing and stay the L1 default. No tracker here charges for agent identities within the limits shown.

| Tracker | 3 accounts | 10 accounts | 30 accounts | What forces the step |
| --- | --- | --- | --- | --- |
| Files in git | $0 | $0 | $0 | Nothing |
| Linear Free | $0 | $0 | $0 | 250 issues or 2 teams |
| Linear Basic, $10, billed yearly | $30 | $100 | $300 | 5 teams, then Business at $16: $48, $160, $480 |
| Jira Free | $0 | $0 | Not available | The 11th user: $0 to $93.28 on Standard |
| Jira Standard, $8.48 | $25.44 | $84.80 | $254.40 | Premium at $15.56: $46.68, $155.60, $466.80 |

For Linear the factory’s own output triggers the step. At 20 tasks a day, 250 issues last under two weeks. Keep tasks in the work state and send only intents to the tracker. Jira includes 5 service accounts, after which it needs an add-on.

## Observability cost

Volume drives this cost, and the factory has no measured volume yet. The table assumes, per operator per month, 500 metric series, 5 GB of logs and traces, and 1 KB per event. These three figures are guesses.

| Platform | 3 operators | 10 operators | 30 operators | What drives the price |
| --- | --- | --- | --- | --- |
| Evidence ledger only | $0 | $0 | $0 | No dashboards or alerts beyond the factory’s own |
| Grafana Cloud | $0 (Free) | $75 (Pro) | $322.50 (Pro) | Viewers: $8 each after the first 3. With 3 viewers it is $19 and $106.50 |
| Honeycomb | $0 (Free) | $150 (Pro) | $450 (Pro) | Events: free up to 20 million. Above that the Pro plan, at $3 per million for all events, from $150. Seats are unlimited |
| Datadog, billed yearly | $140.55 | $468.50 | $1,405.50 | Custom metrics are over half: $5 per 100 series |

Datadog counts each operator machine as a host, with logs kept 7 days. Its price page does not state how many custom metrics are included, so the real figure may be lower. A task id used as a metric label would multiply the metric lines on Grafana and Datadog.

## What this means for a factory

1. **Up to 5 people:** GitLab Free or Azure DevOps protect the work state for $0. GitHub Team costs $12 and adds the signed-commit rule.
2. **From 6 people:** GitHub Team is the cheapest hosted plan documented to cover all three protections. Azure DevOps is $10 cheaper at 10 people, but no signed-commit rule was found.
3. **On any host:** keep routine code where the routine’s key cannot write, and run the P20 key probes on the exact plan before trusting it.

## Not settled

- Whether GitHub Pro enforces rules on a private personal repository.
- Whether a Bitbucket token can push to a branch that restricts only force-push and deletion.
- Whether GitLab service accounts count toward the 5-user limit on Free. The documentation says only that they take no seat.
- Forgejo’s exact behaviour. Its documentation is brief, so the row combines its API fields with the source code of Gitea, the project it was forked from.

Running P20’s four key probes on a scratch repository would settle the first two.

## Sources

Pages were read on 21 Dec 2026, some as stored copies. Copies older than a week carry their date.

- GitHub: [plans and prices](https://github.com/pricing) (6 Dec), [ruleset rules](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets) (30 Oct), [bypass list](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/creating-rulesets-for-a-repository) (22 Oct), [protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches), [deploy keys](https://docs.github.com/en/authentication/connecting-to-github-with-ssh/managing-deploy-keys) (6 Dec), [deploy key policy](https://docs.github.com/en/enterprise-cloud@latest/organizations/managing-organization-settings/restricting-deploy-keys-in-your-organization) (3 Dec), [runner prices](https://docs.github.com/en/billing/reference/actions-runner-pricing), [included usage](https://docs.github.com/en/billing/reference/product-usage-included) (31 Dec), [schedules that stop](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows) (31 Dec)
- GitLab: [prices](https://about.gitlab.com/pricing/), [protection rules](https://docs.gitlab.com/user/project/repository/branches/protection_rules/), [protected branches API](https://docs.gitlab.com/api/protected_branches/), [deploy keys](https://docs.gitlab.com/user/project/deploy_keys/), [push rules](https://docs.gitlab.com/ee/user/project/repository/push_rules.html), [service accounts](https://docs.gitlab.com/user/profile/service_accounts/), [user limit](https://docs.gitlab.com/user/free_user_limit/), [compute minutes](https://docs.gitlab.com/ci/pipelines/compute_minutes/)
- Bitbucket: [prices](https://www.atlassian.com/software/bitbucket/pricing), [licensing and minutes](https://www.atlassian.com/licensing/bitbucket), [branch restrictions](https://www.atlassian.com/blog/bitbucket/take-control-with-branch-restrictions), [access keys](https://support.atlassian.com/bitbucket-cloud/docs/set-up-repository-access-keys-on-linux/), [tokens on restricted branches](https://community.atlassian.com/forums/Bitbucket-questions/How-do-I-grant-write-access-to-restricted-brances-via-repo/qaq-p/2249496) (community answer, 23 Nov)
- Azure DevOps: [prices](https://azure.microsoft.com/en-us/pricing/details/devops/azure-devops-services/), [branch permissions](https://learn.microsoft.com/en-us/azure/devops/repos/git/branch-permissions?view=azure-devops), [service principals](https://learn.microsoft.com/en-us/azure/devops/integrate/get-started/authentication/service-principal-managed-identity?view=azure-devops), [build identity](https://learn.microsoft.com/en-us/azure/devops/pipelines/scripts/git-commands?view=azure-devops&amp=&tabs=yaml) (19 Nov), [free minutes](https://learn.microsoft.com/en-us/azure/devops/pipelines/licensing/concurrent-jobs?view=azure-devops)
- Forgejo, Gitea and Codeberg: [Forgejo protection](https://forgejo.org/docs/latest/user/protection/), [Forgejo API fields](https://www.rubydoc.info/gems/forgejo/Forgejo/CreateBranchProtectionOption), [Gitea push check](https://gitea.psi.ch/gitea/gitea/src/commit/12cb1d2998f2a307713ce979f8d585711e92061c/routers/private/hook_pre_receive.go) (undated copy), [Codeberg FAQ](https://docs.codeberg.org/getting-started/faq/)
- Trackers: [Linear prices](https://linear.app/pricing), [Linear agents](https://linear.app/docs/agents-in-linear), [Jira prices](https://www.atlassian.com/software/jira/jira/pricing), [Atlassian service accounts](https://support.atlassian.com/user-management/docs/understand-service-accounts/)
- Observability: [Grafana Cloud](https://www.grafana.com/pricing/), [Honeycomb](https://www.honeycomb.io/pricing), [Honeycomb 2026 plan change](https://docs.honeycomb.io/get-started/honeycomb/2026-pro-plan-changes) (27 Oct), [Datadog](https://datadoghq.com/pricing/list)
