<img width="2172" height="724" alt="Syllo Under a Starlit CLI Sky" src="https://github.com/user-attachments/assets/ec019b90-a00f-4835-ade4-06143da9e019" />

# Syllo

Journal your work per project, then turn your notes into a LinkedIn post.

- **Journal** what you did and learned, one line at a time, per project.
- **Draft** a post from a project's notes. You read and edit it before posting.
- **Local-first**: your notes live in one file on your own computer.

## Install

### 1. Install uv

uv installs and runs Python tools. It also fetches a suitable Python for you if needed.

Windows (PowerShell):

```
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

macOS and Linux:

```
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Close the terminal and open a new one.

### 2. Install syllo

```
uv tool install git+https://github.com/YOUR-GITHUB-USERNAME/syllo#subdirectory=cli
```

Check that it worked:

```
syllo --version
```

If the terminal says the command isn't found, run `uv tool update-shell` and open a new terminal.

### 3. Set it up

```
syllo init
```

It asks three things:

1. **Groq API key** (optional): used only by `syllo draft`. Create one at https://console.groq.com/keys. You can skip this and add it later by running `syllo init` again.
2. **Where to store your notes**: press Enter to accept the default.
3. **Your first project**: a name, and one line on why you're building it.

## Use it

```
syllo add "Fixed the login bug: the token expired before the redirect"
syllo list
syllo draft
```

`syllo draft` writes a post from the latest notes of your current project. Read it, edit it, and post it yourself.

| Command                           | What it does                                        |
| --------------------------------- | --------------------------------------------------- |
| `syllo init`                      | Guided setup                                        |
| `syllo project new NAME -d "why"` | Create a project                                    |
| `syllo project list`              | List projects (current one marked with `*`)         |
| `syllo project use NAME`          | Switch the current project                          |
| `syllo add "text"`                | Add a note (`-p NAME` for another project)          |
| `syllo list`                      | Show a project's notes (`-n 5` for the latest 5)    |
| `syllo edit ID "new text"`        | Edit a note (ID is shown by `syllo list`)           |
| `syllo delete ID`                 | Delete a note                                       |
| `syllo draft`                     | Draft a post (`--dry-run` shows what would be sent) |
| `syllo config`                    | Show where your files are and what is set up        |

## Where your data lives

Everything is in one folder: `~/.syllo` (on Windows, `C:\Users\<you>\.syllo`).

- `syllo.db`: your notes (SQLite). Run `syllo config` to see the exact path.
- `.env`: your settings, including your Groq key.

Don't put the database in a folder that OneDrive, Dropbox or iCloud syncs, because syncing a database while it's in use can corrupt it. To back it up, copy the file while syllo isn't running.

## Privacy

Notes stay on your computer. `syllo draft` is the only command that sends anything: it sends your project name, description and the selected notes to Groq to write the draft. Run `syllo draft --dry-run` to see exactly what would be sent. Your Groq key is stored as plain text in `~/.syllo/.env`, so keep that file private.

## Update and uninstall

```
uv tool upgrade syllo-cli
uv tool uninstall syllo-cli
```

Uninstalling doesn't delete your notes. They stay in `~/.syllo` until you delete that folder.

## Troubleshooting

| You see                     | Do this                                              |
| --------------------------- | ---------------------------------------------------- |
| `syllo: command not found`  | Run `uv tool update-shell`, then open a new terminal |
| `No Groq API key found`     | Run `syllo init` and paste a key                     |
| `Groq rejected the API key` | Create a new key and run `syllo init` again          |
| `Groq rate limit reached`   | Wait a minute and try again                          |
| `No current project`        | Run `syllo project new "name"`                       |

## Development

```
git clone https://github.com/YOUR-GITHUB-USERNAME/syllo
cd syllo/cli
uv sync
uv run pytest
uv run syllo --help
```

## License

MIT
