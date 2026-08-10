# MAC Changer Pro

A Linux command-line MAC address spoofing utility written in Python.

## Features

- Change a network interface MAC address
- Display the permanent/original MAC address
- Automatically rotate MAC addresses
- Restore the original MAC after Auto Mode exits
- MAC change history
- Colored terminal interface using Rich
- Optional AI assistant powered by Anthropic

## Requirements

- Linux
- Python 3
- `iproute2`
- `ethtool`

## Installation

Clone the repository:

```
git clone YOUR_GITHUB_REPOSITORY_URL
cd YOUR_REPOSITORY_NAME
```

Create a virtual environment:

```
python3 -m venv .venv
```

Activate it:

```
source .venv/bin/activate
```

Install the Python dependencies:

```bash
pip install -r requirements.txt
```

If `ethtool` is not installed:

```bash
sudo apt install ethtool
```

## Usage

Show the help menu:

```bash
sudo .venv/bin/python MacChanger.py --help
```

Show the original MAC address:

```bash
sudo .venv/bin/python MacChanger.py -i eth0 --original
```

Change the MAC address:

```bash
sudo .venv/bin/python MacChanger.py -i eth0 -m 02:11:22:33:44:55
```

Automatically rotate the MAC address:

```bash
sudo .venv/bin/python MacChanger.py -i eth0 --auto --interval 10
```

Show MAC change history:

```bash
sudo .venv/bin/python MacChanger.py --history
```

## AI Assistant

The AI assistant is optional.

To use it, you need your own Anthropic API key.

Set the environment variable:

```bash
export ANTHROPIC_API_KEY="YOUR_API_KEY"
```

Then run:

```bash
sudo --preserve-env=ANTHROPIC_API_KEY .venv/bin/python MacChanger.py -i eth0 --original -c
```

Do not put your API key directly inside `MacChanger.py` or upload it to GitHub.

## .gitignore

The repository should ignore local environments, secrets, logs, and generated files:

```gitignore
.venv/
venv/
__pycache__/
*.pyc
.env
.mac_changer.log
.mac_changer_history.json
```

## Disclaimer

This tool is intended for educational purposes and authorized testing on systems and networks you own or have permission to test.

## Author

Saif Al-Deen
