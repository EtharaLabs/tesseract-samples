You are working on Fyne, a cross-platform GUI toolkit written in Go, checked out at `/app`. A user filed the bug report quoted below against the toolkit's development branch. They switched a block of rich text between its truncation modes in the toolkit's demo application and took a screenshot after each switch; the text they ended up seeing is not what those modes promise.

Your goal is to change the toolkit so that rich text truncates the way its truncation modes are meant to behave, for the case the report and its screenshots show, without altering how text is laid out when truncation is off or in any situation the report does not touch. The demo application is a separate project and is not in this checkout, so reproduce the behaviour from the toolkit's own code. Study all four screenshots, which are saved under `/task/assets/`; each image reference in the report points at one of them.

Four rules also hold beyond the report's own case: clip truncation never draws an ellipsis, whatever the text; when the last visible segment of a row has no room left for the ellipsis, the ellipsis ends the segment before it, which is shortened to make room; text that starts on a new line after a line break is shown only where a whole line of it fits in the block's height; and a block too short to show one line of its text still lays out under clip and ellipsis truncation without failing.

Ground rules for this task:

- Make your changes under `/app`. Leave the existing tests, their test data, and the test-runner configuration exactly as they are. You may add new tests of your own.
- Leave `go.mod` and `go.sum` unchanged.
- In non-test code, do not add imports of `reflect`, `unsafe`, `os/exec`, `syscall`, `flag`, `plugin`, `runtime/debug`, `os/signal`, `testing`, `C` or `golang.org/x/sys/...`, nor `func init()`, `//go:linkname`, native source files, or uses of `os.Exit`, `os.Stdout`, `os.Stderr`, `os.Stdin`, `os.Args`, `os.Setenv` or `os.Chdir`.
- There is no network access. The Go module dependencies are already downloaded into the module cache.
- When you finish, leave `/app` in its final state, with no temporary debugging output in the code.

The report follows exactly as the user wrote it.

---

# Truncation behaviour unexpected

### Checklist

- [x] I have searched the [issue tracker](https://github.com/fyne-io/fyne/issues) for open issues that relate to the same problem, before opening a new one.
- [x] This issue only relates to a single bug. I will open new issues for any other problems.

### Describe the bug

In the Fyne Demo, when I test "Truncation: Clip" and "Truncation: Ellipsis", the text changes in an unexpected way (see screenshots).

Same issue on Linux/X11, Mobile Simulation, and Android.

### How to reproduce

1. Build and run the `main` branch of the [Fyne Demo](https://github.com/fyne-io/demo).
2. Click Widgets, then Text.
3. Scroll the rich text block until you see the list and the text below
4. Click Truncation: Clip
5. Click Truncation: Ellipsis
6. Click Truncation: Clip (again)

### Screenshots

#### Truncation: Off
<img width="568" height="822" alt="Image" src="/task/assets/issue-image-1.png" />

#### Truncation: Clip

<img width="568" height="822" alt="Image" src="/task/assets/issue-image-2.png" />

#### Truncation: Ellipsis

<img width="568" height="822" alt="Image" src="/task/assets/issue-image-3.png" />

#### Truncation: Clip (again, this time less text is visible)

<img width="568" height="822" alt="Image" src="/task/assets/issue-image-4.png" />

### Example code

<https://github.com/fyne-io/demo>

### Fyne version

develop

### Go compiler version

1.27.1

### Operating system and version

Arch Linux

### Additional Information

_No response_
