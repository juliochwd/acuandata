# Install AcuanData: instructions for AI agents

AcuanData gives an AI assistant official Indonesian statistics from the WebAPI of BPS (Statistics Indonesia), with sources
and citations. It consists of a small MCP server that runs on the person's own computer and the skill `riset-bps`. It needs
Python 3.9 or newer, no packages, and a free BPS API key that belongs to the person.

The person who sent you here wants it in the application they are using now. Read this page to the end before you run anything.

## Rules

1. **Speak their language, in plain words.** Most are Indonesian researchers who do not program. Run the commands yourself.
2. **Ask once before you change anything.** Name what you will add and where, then wait for a yes.
3. **Never touch the API key.** Do not ask for it in the chat, read its file, or put it in a command or a settings file. The key
   is typed in the window of step 3. If the person pastes it into the chat, do not use it. Tell them to delete that
   application at BPS and create a new one, because the key now stands in the conversation.
4. **Leave other settings alone.** Use the commands below, which add one entry. Do not rewrite a settings file. If `acuandata`
   is there already, see [Update](#update-or-remove).
5. **Stay inside the permissions of the application.** If it blocks a step, ask the person through the application.
6. **Say what is true.** If a step fails, stop, and give the step, the message and what can be done. It is installed only
   when step 4 has worked.

## 1. Find out where you are

| You are running in | Continue with |
|---|---|
| Claude Code, in a terminal or in the Code tab of the Claude app | [Claude Code](#claude-code) |
| Codex, or the ChatGPT app on a computer with access to its files | [Codex](#codex-and-the-chatgpt-app) |
| OpenCode or Pi | [OpenCode and Pi](#opencode-and-pi) |
| The chat of the Claude app on a computer, where you cannot run commands | [Claude Desktop](#claude-desktop) |
| Another application on a computer that can start local MCP servers | [Other applications](#other-applications) |
| A browser, a phone, or a session in the cloud | Stop. The server has to run on the person's computer. Name the applications above. |

If you cannot tell, ask the person which application they are using.

Then check Python, except for Claude Desktop, which brings its own:

```
python3 --version
```

- **Windows:** if the command is missing or opens the Microsoft Store, ask the person to install the
  [Python install manager](https://www.python.org/downloads/windows/) from python.org.
- **macOS:** if it shows `xcrun: error` or offers the *command line developer tools*, ask the person to choose **Install** and
  wait until that has finished.

## 2. Install

Every way ends with a folder that holds `server.py`. Below, `PLUGIN` stands for the full path of that folder and `HOME` for the full
path of the person's home folder. Write both out, and keep the quotes, because names of people can contain spaces.

The commands for Claude Code and Codex need Git, which Windows does not bring. If `git --version` fails, do not make the person
install it. Unpack <https://github.com/juliochwd/acuandata/archive/refs/heads/main.zip> to a folder that stays, such as
`HOME/acuandata`, and give the full path of the folder that holds `README.md` in place of `juliochwd/acuandata`.

### Claude Code

```
claude plugin install acuandata --marketplace juliochwd/acuandata
claude plugin list --json
```

`PLUGIN` is the `installPath` of `acuandata@acuandata`. If `claude` is not found, use the program that the variable
`CLAUDE_CODE_EXECPATH` names. Claude Code 2.1.292 or newer is needed. If the installation reports that an option is not set, that
is fine: step 3 replaces it.

### Codex and the ChatGPT app

```
codex plugin marketplace add juliochwd/acuandata
codex plugin add acuandata@acuandata
```

The second command prints `PLUGIN` as `Installed plugin root`. If `codex` is not found on macOS, use
`/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex`.

### OpenCode and Pi

Download AcuanData to a folder that stays. If `HOME/acuandata` holds something else, choose another name.

```
git clone --depth 1 https://github.com/juliochwd/acuandata "HOME/acuandata"
```

Without Git, unpack the zip file named above. `PLUGIN` is the folder `plugins/acuandata` inside the download.

Copy the folder `PLUGIN/skills/riset-bps` to `HOME/.agents/skills/riset-bps`, where both applications look for skills. Then add
the server. Run only the line of the application you are in:

```
opencode mcp add acuandata --global -- python3 "PLUGIN/server.py"
pi mcp add acuandata -- python3 "PLUGIN/server.py"
```

### Claude Desktop

You cannot install it from the chat. Guide the person, one step at a time:

1. Download the file ending in `.mcpb` from <https://github.com/juliochwd/acuandata/releases/latest>.
2. Open **Settings > Desktop app** and choose **Manage** beside **Extensions**. Some versions show **Extensions** directly.
3. Drag the file onto that page, choose **Install**, and type the API key in its field. Step 3 below tells how to get a key.
4. For the research guide, download `riset-bps-….zip` from the same page and add it at <https://claude.ai/customize/plugins> with
   **Add > Upload plugin**.

Then ask the person to start a new conversation with the question in step 4.

### Other applications

Download AcuanData as for OpenCode, and add a local MCP server (stdio) named `acuandata` that runs `python3 "PLUGIN/server.py"`, in
the way the application describes. If it reads skills, add `PLUGIN/skills/riset-bps`. Tell the person that this
application has not been tested. If it knows no MCP servers, the script in the skill does the same work:
`python3 "PLUGIN/skills/riset-bps/scripts/bps.py" --help`.

## 3. The API key

If `HOME/.config/acuandata/bps_api_key` exists already (check that it is there, do not read it), go to step 4.

If the person has no key yet, they register one application at <https://webapi.bps.go.id/developer/>. It is free, and only they
can do it. These entries fit: title `AcuanData`, address `https://github.com/juliochwd/acuandata`, type *Web Application*,
information *Pemakaian pribadi nonkomersial. Mencari, mengambil, dan mengutip data BPS lewat asisten AI.*

When they have the key, tell them that a small window named AcuanData is about to open, perhaps behind other windows, and that they
paste the key there and not in the chat. Then run this and allow it ten minutes:

```
python3 "PLUGIN/skills/riset-bps/scripts/bps.py" set-key
```

It checks the key with BPS, saves it in that file, outside every project folder and readable only by the person, and prints
where, never the key itself. It has worked when the output says `"accepted_by_bps": "yes"`. A key that BPS rejects is not saved: most
often it was not copied completely. If no window can open, or the person sees none, ask them to run the same command in their own
terminal, where typing stays hidden. If your application blocks windows, the network or files outside the project, ask the person for permission through the application.

## 4. Prove that it works

Ask for one real figure:

```
python3 "PLUGIN/skills/riset-bps/scripts/bps.py" get var:3500:497 --row "Jawa Timur"
```

It works when the answer holds a value, the unit `Persen` and a `source` with an address at bps.go.id. A figure with
`"from_cache": true` was stored earlier and does not prove the key; the `"yes"` of step 3 does.

Then check the connection. `opencode mcp list` (repeat it after a few seconds if it is empty) or `pi mcp list` must show
`acuandata` as connected. In Claude Code, `claude mcp list` shows it too, or says *Not checked* in a folder the person has not
trusted, which is no failure. Codex shows it only in a new session.

The new tools appear in a **new** conversation. Ask the person to open one and to send this question. Its answer should name the
table, the unit, the BPS link and the access date:

> Berapa persentase penduduk miskin Jawa Timur yang terbaru? Sertakan sumbernya.

## 5. Tell the person

- What you installed, where, and the figure from step 4 with its source.
- What is left for them: the new conversation.
- Two questions to try, such as *Bandingkan tingkat pengangguran terbuka Papua dan Indonesia* or *Periksa naskah artikel saya sebelum
  dikirim ke jurnal*.
- That AcuanData is a personal project and not an official product of BPS, and that they stay responsible for what they
  publish.

## Update or remove

| | Update | Remove |
|---|---|---|
| Claude Code | `claude plugin update acuandata@acuandata` | `claude plugin uninstall acuandata@acuandata`, then `claude plugin marketplace remove acuandata` |
| Codex | `codex plugin marketplace upgrade acuandata`, then `codex plugin add acuandata@acuandata` | `codex plugin remove acuandata@acuandata`, then `codex plugin marketplace remove acuandata` |
| OpenCode | `git -C "HOME/acuandata" pull`, then copy the skill again | Take `acuandata` out of the settings file it was added to, then see below |
| Pi | As for OpenCode | `pi mcp remove acuandata`, then see below |

An installation from the zip file is updated by unpacking a new one in the same place.

For OpenCode and Pi, removing also means deleting the folders `HOME/.agents/skills/riset-bps` and `HOME/acuandata`. First make sure
that no other application still uses them.

The key is the file `HOME/.config/acuandata/bps_api_key`. Name what you are about to delete, and ask before you do.
