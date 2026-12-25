# Kinds of mistake: `field_parser`

From `spec.md` alone. The order says nothing about how likely a kind is.

| Kind | Rule it breaks | The mistake |
|---|---|---|
| `join-after-comments` | Lines are joined before anything else | A comment that ends in a backslash doesn't take in the next line. |
| `join-spaces` | Spaces at the start of the next line are removed | The joined line keeps them, or loses the spaces before the backslash too. |
| `line-number` | A joined line has the number of its first line | Errors are given another number, such as that of the last line or a count after joining. |
| `comment-start` | `#` needs the start of the line or a space before it | A `#` inside a word starts a comment, or one after a space doesn't. |
| `quoted-marks` | Commas and `#` in quoted text are ordinary | A comma or `#` in quotes splits the item or cuts the line. |
| `quoted-text` | Quoted text is kept, two double quotes stand for one | Spaces inside quotes are removed, or doubled quotes are not turned into one. |
| `empty-items` | Items with nothing in them are left out, unless quoted | An empty item is kept, or `""` is left out. |
| `letter-case` | Keys ignore case, section names don't | Keys that differ only in case stay apart, or sections that do are merged. |
| `section-again` | A repeated header goes on with the earlier section | The section starts afresh, or is listed twice. |
| `section-list` | Order of first appearance, without empty sections | Empty sections are listed, or a section is placed by its first key. |
| `set-place` | `=` moves the key to the end, `+=` doesn't | A key that is set again keeps its place, or one that is added to moves. |
| `set-nothing` | `=` without items removes the key | The key stays, with its old items or with none. |
| `error-effect` | A line with an error has no effect | Part of a bad line is used, or a bad header ends the section before it. |
| `error-missed` | What counts as an error | A line with wrong quotes, a wrong name or text after a header is accepted. |
