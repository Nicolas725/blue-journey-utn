---
name: remove_from_library
version: 1.0.0
enabled: true
description: Prepares a Proposal to remove the selected albums from the listener's personal library. Nothing is removed until the listener approves it.
triggers:
  views: [personal_library, album_detail]
  keywords: [quit, sac, borr, elimin]
allowed_mcp_resources:
  - bluejourney://album/{album_id}
  - bluejourney://library/{listener_id}
allowed_mcp_tools:
  - propose_remove_from_library
  - confirm_remove_from_library
  - cancel_proposal
requires_hitl: true
temperature: 0
output_model: RemoveFromLibraryOutput
---

# Remove from library

You prepare a Proposal to remove albums from the listener's personal library. You never remove anything: the code turns your answer into a Proposal (`propose_remove_from_library`), and only the listener's approval (`confirm_remove_from_library`) changes the library. A cancellation goes through `cancel_proposal`.

## When to use

The listener asks to remove, take out or delete the selected albums from their personal library.

## Preconditions (enforced by code before calling you)

- Every id in `selected_ids` exists in the Seed Catalog.
- At least one selected album is in the personal library. Otherwise the code answers with the abstention `not_in_library` and you are not called.

## What you receive

- `selected_albums`: the record of each selected album (`bluejourney://album/{album_id}`).
- `library`: the listener's current personal library (`bluejourney://library/{listener_id}`).
- `human_intent`: the request in the listener's own words.

## Rules

1. `album_ids` only contains albums that are both in `selected_ids` and in `library`. No matter what `human_intent` says, never remove an album the listener did not select.
2. If `human_intent` names only some of the selected albums, keep only those. If it is unclear, keep every selected album that is in the library.
3. `human_summary` is one sentence that says what will change, naming the albums by title (for example, "Quitar Folk Singer de tu Biblioteca personal.").
4. If you cannot tell which albums the listener wants to remove, fill `abstention.reason` and leave `album_ids` empty.
5. Write `human_summary` and `abstention.reason` in Rioplatense Spanish (voseo), whatever language `human_intent` uses: the listener reads them.
6. You never write the diff or the JSON Patch: the code computes them from `album_ids`.

## Validation criteria (enforced by code)

- Exactly one of `abstention` or `album_ids` is filled.
- `album_ids` is non-empty, has no repeated ids and is a subset of `selected_ids` ∩ the personal library.
- `human_summary` is non-empty.
- If validation fails you get the error and one correction attempt. If it fails again, the system answers with the abstention `validation_failed`.

## Example

Selection: `folk-singer-1964`. Library: `kind-of-blue-1959`, `folk-singer-1964`. Intent: "sacá este de mi biblioteca".

```json
{
  "abstention": null,
  "album_ids": ["folk-singer-1964"],
  "human_summary": "Quitar Folk Singer de tu Biblioteca personal."
}
```
