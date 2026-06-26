# miro-list

Export your Miro boards to CSV.

## Overview

`miro-list` fetches all boards from your Miro workspace and exports them to a CSV file with board metadata (ID, name, team, author, view link, creation date).

## Installation

### Requirements
- Python 3.8+
- `uv` (Python package manager)

### Setup

1. Clone or navigate to this repository
2. Install dependencies:
   ```bash
   uv sync
   ```

## Configuration

You need a Miro API token. Get one from [Miro Developer Settings](https://miro.com/app/settings/account/dev-token).

### Provide your API key

Choose one method:

**Option 1: Environment variable (recommended for automation)**
```bash
export MIRO_API_KEY="your-api-token-here"
python main.py
```

**Option 2: System keyring (recommended for local use)**
```bash
# Store your token in the system keyring
python -c "import keyring; keyring.set_password('miro.com', 'MIRO_API_KEY', 'your-api-token-here')"
python main.py
```

The script tries the environment variable first, then falls back to the system keyring.

## Usage

```bash
python main.py
```

This will:
1. Connect to the Miro API using your token
2. Fetch all boards from your workspace (paginated in batches of 50)
3. Export results to `boards.csv`
4. Print progress to the console

### Example output

```
Fetched 50 boards (total: 50)
Fetched 50 boards (total: 100)
Fetched 30 boards (total: 130)
130 Boards exportiert
```

### Output file

`boards.csv` contains:
- **id**: Board ID
- **name**: Board name
- **team**: Team name (if assigned)
- **author**: Board creator
- **viewLink**: Direct link to the board in Miro
- **createdAt**: ISO 8601 creation timestamp

Example:
```csv
id,name,team,author,viewLink,createdAt
b1234567890,Project Alpha,Engineering,Alice,https://miro.com/app/board/...,2024-01-15T10:30:00Z
b2345678901,Design System,,Bob,https://miro.com/app/board/...,2024-02-20T14:22:00Z
```

## Troubleshooting

**"MIRO_API_KEY not defined"**
- Set your API token via environment variable or keyring (see Configuration section)

**"401 Unauthorized"**
- Check that your API token is valid and hasn't expired
- Regenerate it in [Miro Developer Settings](https://miro.com/app/settings/account/dev-token)

**"Failed to write CSV"**
- Check that you have write permissions in the current directory
- Ensure your disk isn't full

**Empty CSV or zero boards exported**
- Verify you have boards in your Miro workspace
- Check that your API token has the correct permissions (read access to boards)

## License

MIT