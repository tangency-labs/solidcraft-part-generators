#!/bin/bash
# SolidCraft's own installer file at tag $1, unmodified; the two small things it borrows from its neighbors are cut out of the same tag.
set -euo pipefail
cd "$(dirname "$0")/src"
get() { gh api -H 'Accept: application/vnd.github.raw' "repos/tangency-labs/solidcraft/contents/crates/ui-egui/src/workshop/$1?ref=$TAG"; }
TAG=$1
get library.rs > library.rs
get index.rs > /tmp/index.rs
get link.rs > /tmp/link.rs
{ echo '#[derive(Clone, Debug, PartialEq, Eq)]'; sed -n '/^pub enum Refusal {/,/^}/p' /tmp/index.rs; } > index.rs
{ grep -E '^(pub )?const MAX_SEGMENT' /tmp/link.rs; sed -n '/^pub(crate) fn segment/,/^}/p' /tmp/link.rs; } > link.rs
grep -n 'MAX_ENTRIES\|MAX_BYTES' library.rs
