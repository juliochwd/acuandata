# Security

## Report a vulnerability

Please do not open a public issue. Use **Report a vulnerability** on the
[Security tab](https://github.com/juliochwd/acuandata/security/advisories/new) of this repository. Say what you found,
how to repeat it, and which version you used. Never include a real API key. You can expect a first answer within seven
days.

Only the newest version receives fixes.

## How this project protects you

- **Your API key** is read from the plugin settings, the variable `BPS_API_KEY`, or a private file. It is sent only to
  `webapi.bps.go.id`, over HTTPS. One module alone can reach the network, and it refuses every other address. Redirects to any other host are refused. It is removed from every address, error, cached answer and
  saved dataset before that leaves the network layer. Tests check both.
- **Answers from BPS are data.** The skill tells the assistant to ignore anything in them that reads like an
  instruction, and the server returns them as structured values.
- **Files are written** by one tool only, inside your home folder or the folder you configured, never into hidden folders
  such as `~/.ssh`, and never over an existing file.
- **No dependencies.** The server and the scripts use only the Python standard library, and nothing is downloaded to run
  them. Development tools are pinned with hashes in `uv.lock`.
- **The optional library extension** sends its OpenRouter key only to `openrouter.ai`, never logs it, and refuses to call a
  model that is not free. It downloads publications only from `bps.go.id` and its model only from Hugging Face, with a
  fixed checksum.
- **Continuous integration** scans the whole git history for secrets.

## If your key leaked

Remove the application at <https://webapi.bps.go.id/developer/>, create a new one, and store the new key. The terms of BPS
also ask you to report such an incident to BPS. A key in git
history stays there after you delete the file, so always replace it.
