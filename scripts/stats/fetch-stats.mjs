// Collect profile statistics from the GitHub GraphQL API and write docs/stats.json.
//
// Env: GITHUB_TOKEN (required), GITHUB_USERNAME (default: nfonseca-dev), STATS_OUT (default: docs/stats.json)
//
// Numbers match what GitHub itself shows:
// - contributions: sum of the contribution calendar for every year with activity
//   (private contributions are counted when "Include private contributions on my profile" is on)
// - lastYear: the calendar total for the last 12 months (the number on the profile graph)
// - projects: distinct repositories with commits by the user that the token can see
// - since: first year with contributions
import { writeFile } from "node:fs/promises";

const token = process.env.GITHUB_TOKEN;
const login = process.env.GITHUB_USERNAME || "nfonseca-dev";
const out = process.env.STATS_OUT || "docs/stats.json";
if (!token) { console.error("GITHUB_TOKEN is required"); process.exit(1); }

async function gql(query, variables) {
  const res = await fetch("https://api.github.com/graphql", {
    method: "POST",
    headers: { Authorization: `bearer ${token}`, "Content-Type": "application/json", "User-Agent": "profile-stats" },
    body: JSON.stringify({ query, variables }),
  });
  const body = await res.json();
  if (!res.ok || body.errors) throw new Error(JSON.stringify(body.errors || body));
  return body.data;
}

const base = await gql(`query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionYears
      contributionCalendar { totalContributions }
    }
  }
}`, { login });

const years = base.user.contributionsCollection.contributionYears;
const lastYear = base.user.contributionsCollection.contributionCalendar.totalContributions;

let contributions = 0;
const repos = new Set();
for (const year of years) {
  const data = await gql(`query($login: String!, $from: DateTime!, $to: DateTime!) {
    user(login: $login) {
      contributionsCollection(from: $from, to: $to) {
        contributionCalendar { totalContributions }
        commitContributionsByRepository(maxRepositories: 100) { repository { nameWithOwner } }
      }
    }
  }`, { login, from: `${year}-01-01T00:00:00Z`, to: `${year}-12-31T23:59:59Z` });
  const c = data.user.contributionsCollection;
  contributions += c.contributionCalendar.totalContributions;
  for (const r of c.commitContributionsByRepository) repos.add(r.repository.nameWithOwner);
}

const stats = {
  contributions,
  lastYear,
  projects: repos.size,
  since: years.length ? Math.min(...years) : new Date().getFullYear(),
  updatedAt: new Date().toISOString().slice(0, 10),
};
await writeFile(out, JSON.stringify(stats, null, 2) + "\n");
console.log(stats);
