# ComfyUI indexed text file reader backlog

Read selected lines from one or more UTF-8 text files in ComfyUI. Implement this on `feature/comfyui-file-reader` from `origin/main` after the current branch merges. The reader works with ordinary text files from any source.

## Prioritization

Scores follow the [ICE template](ICE-BACKLOG.md). File reading and line selection can be tested offline. Index connections, list ordering, and downstream prompt handling also need a smoke test in ComfyUI.

| ID | Backlog item | Impact | Confidence | Ease | ICE | Status |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| RC-09 | Read one or more text files using connected line indices | 9 | 8 | 7 | 504 | Ready |

## Backlog items

### RC-09 Read one or more text files using connected line indices

The existing workflow split prompts at commas and still split them when the exports used semicolons. Commit `7632989` reverted that workaround. A reusable **Read Text File Line** node should select lines by position and return their text directly to downstream nodes.

- **Files.** Accept one filename or a variable-length list of filenames, with one path per line for manual entry and connected input for filenames supplied by the workflow. Each file can have its own name, with no naming pattern or fixed file count. A plain text file containing a list of filenames is also usable as an index by reading it with the same node and connecting its selected line to a second reader's filename input. Resolve relative paths against a documented base directory.
- **Indices.** Use a one-based integer line index that can be entered or connected. Apply one shared index when selecting the same line across several files. Use separate reader instances when files need different indices. For nested selection, connect one index to the reader that chooses a filename and another to the reader that chooses a line inside that file. Either index can be shared with other readers in the graph.
- **Outputs.** Return each selected line as a complete string. Preserve file input order when returning multiple selections as a ComfyUI list, with one string per file. Keep blank lines in the numbering and remove only the line ending. Preserve commas, semicolons, Unicode, and leading or trailing spaces.

For example, `files.txt` might contain `landscapes.txt`, `portraits.txt`, and `still life.txt` on separate lines. File index 2 selects `portraits.txt`. Line index 5 then selects its fifth line. For parallel selection, a shared index can read line 5 from all three files. The existing A/B/C/D exports are one use case. Their pairing and any index mapping belong in the workflow.

**Acceptance criteria**

- [ ] Read a single file and multiple independently named files in input order. Add or remove filenames without changing the node code or relying on a fixed set of file slots. Verify a path containing spaces and a filename supplied through a connection.
- [ ] Verify shared and independent indices in ComfyUI. Chain two readers to select a filename from a list file and then select a line from that file. Check that adjusting either index changes the intended selection.
- [ ] Read both LF and CRLF files, including a file whose last line has no final newline. Verify that an empty line retains its position and that punctuation, Unicode, and surrounding spaces survive. Pass a line containing both commas and semicolons to the downstream prompt encoder as one string.
- [ ] Report missing or unreadable files, invalid UTF-8, and out-of-range indices with enough detail to identify the file and index. Verify that editing the contents at the same path updates the output on the next run.
- [ ] Document installation and wiring for single-file, shared-index, independent-index, and nested selection. Test parsing and selection offline using generic text fixtures and verify the connections in a manual ComfyUI smoke test.

**Completion**

Pending implementation and verification on the follow-up branch.
