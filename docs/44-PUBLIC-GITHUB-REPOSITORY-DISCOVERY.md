# Public GitHub repository discovery

Open Settings → Source Connections. Under **Public GitHub repositories**, enter the exact GitHub.com organization name, for example github, and select **Find repositories**. Results are sorted by name and paged up to 25 at a time. Each result links to GitHub and shows public metadata where available. Public discovery does not clone, enroll, or analyze source code.

Atlas calls the fixed GitHub.com HTTPS API with the public filter, without authentication. Returned entries must be marked public and belong to the requested organization. The service validates organization and page input, disables redirects, bounds response size, and builds repository links from validated names. It does not follow URLs from pagination headers. GitHub availability and anonymous rate limits apply. An empty page or a not-found response does not establish the existence of private repositories.

The **Private repository access** panel explains the approved GitHub App workflow, including App and installation IDs, a server-side key reference, and short-lived installation tokens. It links to GitHub's authorization instructions. Private connections use the separate restricted operator workflow. The local browser does not request or display secrets or retrieve private repositories. The simulated connection on the same page continues to index only bundled samples.

## Verified behavior

The local browser returned 25 live repositories on each of the first two pages for the github organization, with distinct results and links to github.com. A nonexistent organization showed GitHub visibility guidance. Invalid input was rejected. Unit tests verified public filtering, credential-free requests to the fixed host, untrusted link handling, input validation, and rate limit and error responses.

See [GitHub's repository listing API](https://docs.github.com/en/rest/repos/repos#list-organization-repositories), [GitHub App security and end-to-end verification](43-GITHUB-APP-SECURITY-AND-E2E.md), and the [V6.1 onboarding guide](42-V6.1-SIMULATED-GITHUB-ONBOARDING.md).

## Repository Intelligence and source hierarchy

After a successful public lookup, choose **View in Repository Intelligence**. The destination retains the GitHub organization and page in the browser URL. The hierarchy shows GitHub.com, the organization, and the public inventory. **Manage source connections** returns to the same organization and page in Settings.

For indexed samples, choose **Simulated GitHub organization** in Repository Intelligence or **View indexed repositories in Repository Intelligence** in Settings. The hierarchy shows the active source, organization or workspace, repository, and selected file and entity when available. Only the configured simulated selection is shown in its graph. Use **Local workspace** to return to the original synthetic workspace. The public inventory does not acquire source or display indexed graphs. Sign In & API Explorer continues to show its bundled Samsung Account sample snapshot.

Browser verification covered local hierarchy, a one-repository simulated scope through its source file and endpoint, and a round trip between public lookup page two and Repository Intelligence. JavaScript syntax and offline export were also checked.
