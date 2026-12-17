"""W1 (fork): Who holds the fork of temporalcv, and does it carry work not in upstream?

Question: for each fork of brandon-behring/temporalcv, when was it created, what branches does
it have, how far ahead of upstream main is each branch, and did that work reach upstream?

Data: GitHub REST API via read-only `gh api`, 2026-12-08. A fork branch's work counts as
landed if a merged upstream pull request came from it and the merge commit has the same tree
(a squash merge gives a new SHA but an identical tree). No randomness.
"""

import json
import subprocess

UP = "brandon-behring/temporalcv"


def gh(path: str) -> dict | list:
    """Read-only `gh api` GET returning JSON."""
    res = subprocess.run(["gh", "api", path], capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def main() -> None:
    repo = gh(f"repos/{UP}")
    print(f"{UP}: stars={repo['stargazers_count']} forks={repo['forks_count']} "
          f"watchers={repo['subscribers_count']} created={repo['created_at']}")
    prs = gh(f"repos/{UP}/pulls?state=all&per_page=100")
    for fork in gh(f"repos/{UP}/forks"):
        name, owner = fork["full_name"], fork["owner"]
        user = gh(f"users/{owner['login']}")
        print(f"\nfork {name}: owner type={owner['type']} account created={user['created_at']} "
              f"public_repos={user['public_repos']}; fork created={fork['created_at']} "
              f"pushed={fork['pushed_at']}")
        for br in gh(f"repos/{name}/branches"):
            cmp = gh(f"repos/{UP}/compare/main...{owner['login']}:temporalcv:{br['name']}")
            print(f"  branch {br['name']} @ {br['commit']['sha'][:7]}: ahead={cmp['ahead_by']} "
                  f"behind={cmp['behind_by']}")
            for c in cmp["commits"]:
                tree = c["commit"]["tree"]["sha"]
                print(f"    {c['sha'][:7]} {c['commit']['author']['date']} "
                      f"{c['commit']['message'].splitlines()[0]} (tree {tree[:7]})")
                for pr in prs:
                    if pr["head"]["ref"] == br["name"] and pr.get("merged_at"):
                        merged = gh(f"repos/{UP}/commits/{pr['merge_commit_sha']}")
                        same = merged["commit"]["tree"]["sha"] == tree
                        print(f"      -> PR #{pr['number']} merged {pr['merged_at']} as "
                              f"{pr['merge_commit_sha'][:7]}; identical tree: {same}")


if __name__ == "__main__":
    main()
