# The one open pull request auto-merge may merge for a green run: not a draft, at the run's exact commit, from a branch
# of this repository (never a fork), by Krish or the Actions bot, and not labelled `keep` (AGENTS.md, "Authority": a pull
# request labelled keep waits for Krish). Same rule as growth-mindmake's.
def allowed_author: (.author.login // "") as $a
  | ($a == "krishanraja" or $a == "github-actions" or $a == "app/github-actions" or $a == "github-actions[bot]");
[ .[]
  | select(.isDraft | not)
  | select(.headRefOid == $sha)
  | select(.isCrossRepository == false)
  | select((.headRepositoryOwner.login // "") == $owner)
  | select(allowed_author)
  | select(([.labels[]?.name | ascii_downcase] | index("keep")) | not)
][0].number // empty
