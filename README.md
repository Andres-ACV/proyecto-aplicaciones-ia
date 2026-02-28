# Universal Robot RL — Webots Project

A reinforcement learning project that trains a **Universal Robot (UR3e/UR5e/UR10e)** equipped with a **Robotiq 3F Gripper** to pick and place cans on a conveyor belt, using a Deep Q-Network (DQN) implemented in PyTorch.

## Project Structure

```
├── requirements.txt                  # Python dependencies
├── README.md
├── controllers/
│   └── ure_controller/
│       ├── ure_controller.py         # Main RL controller (DQN training loop)
│       ├── ajuste_manual_ur3e.py     # Manual joint control via keyboard
│       ├── calibracion de ejeX.py    # End-effector X-axis calibration utility
│       └── runtime.ini               # Webots Python runtime configuration
└── worlds/
    └── ure.wbt                       # Webots world file (R2025a)
```

### Controller Descriptions

| File | Purpose |
|---|---|
| `ure_controller.py` | Runs the DQN training loop: the robot picks a can from the conveyor, chooses an X position to place it, and learns to match an obstacle's position. Results are saved to `resultados.csv`. |
| `ajuste_manual_ur3e.py` | Keyboard-based manual joint control (`Q/A`, `W/S`, `E/D`, `R/F`) for testing and fine-tuning joint positions. |
| `calibracion de ejeX.py` | Sweeps the elbow joint to map joint angles → end-effector X positions, generating a calibration table. |

---

## Prerequisites

- **Webots R2025a** — [Download here](https://cyberbotics.com/doc/guide/installation-procedure)
- **Python 3.10+** — [Download here](https://www.python.org/downloads/)
  > Make sure to check **"Add Python to PATH"** during installation.

---

## Setup Guide

### 1. Clone or download the project

Place the project folder anywhere on your system, for example:

```
C:\Users\YourName\Documents\prueba
```

### 2. Create a virtual environment

Open a terminal (PowerShell or Command Prompt), navigate to the project root, and run:

```powershell
cd "C:\Users\YourName\Documents\prueba"
python -m venv venv
```

> **Troubleshooting:** If `python -m venv venv` fails with an `ensurepip` error, create it without pip first, then bootstrap it manually:
> ```powershell
> python -m venv --without-pip venv
> .\venv\Scripts\Activate.ps1
> python -m ensurepip --upgrade
> ```

> **PowerShell script execution error?** If you see `"running scripts is disabled on this system"`, run this once:
> ```powershell
> Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned -Force
> ```

### 3. Activate the virtual environment

```powershell
.\venv\Scripts\Activate.ps1
```

You should see `(venv)` at the beginning of your terminal prompt.

### 4. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

This installs:
- **NumPy** — numerical computations
- **PyTorch** — deep Q-network (DQN) implementation

### 5. Configure Webots to use the virtual environment

Webots needs to know which Python executable to use so it can find the installed packages.

#### Option A — Webots Preferences (recommended)

1. Open **Webots**
2. Go to **Tools → Preferences**
3. In the **Python command** field, enter the **full path** to the venv's Python executable:
   ```
   C:\Users\YourName\Documents\prueba\venv\Scripts\python.exe
   ```
4. Click **OK**

> **Note:** This setting is global — it applies to all Webots projects. If you work on multiple projects with different environments, use Option B instead.

#### Option B — `runtime.ini` (per-project)

Edit the file `controllers/ure_controller/runtime.ini` and set the absolute path to the venv Python:

```ini
[python]
COMMAND = C:\Users\YourName\Documents\prueba\venv\Scripts\python.exe
```

> Replace `C:\Users\YourName\Documents\prueba` with the actual path to your project folder.

### 6. Open the world in Webots

1. Open **Webots**
2. Go to **File → Open World...**
3. Navigate to the project folder and open `worlds/ure.wbt`
4. The simulation should start and the `ure_controller` will run using the virtual environment

---

## Running the Simulation

Once setup is complete:

1. Open `worlds/ure.wbt` in Webots
2. Press the **Play** button (or `Ctrl+Shift+P` to run in real-time)
3. The robot will:
   - Wait for a can on the conveyor belt
   - Pick it up with the Robotiq gripper
   - Use the DQN to choose a placement X position
   - Learn from the reward signal (correct/incorrect placement)
4. After **30 episodes**, results are saved to `resultados.csv` in the controller directory

### Using the Manual Controller

To test joint positions manually:

1. In the Webots scene tree, select the robot node
2. Change the `controller` field to `ajuste_manual_ur3e`
3. Reload the world
4. Use the keyboard controls:
   - `Q`/`A` — shoulder lift joint (+/−)
   - `W`/`S` — elbow joint (+/−)
   - `E`/`D` — wrist 1 joint (+/−)
   - `R`/`F` — wrist 2 joint (+/−)
   - `ESC` — exit

---

## Troubleshooting

| Problem | Solution |
|---|---|
| `ModuleNotFoundError: No module named 'numpy'` | Webots is not using the venv. Double-check the Python command in **Tools → Preferences** or in `runtime.ini`. |
| `runtime.ini` is ignored | Make sure the file is inside the controller folder (`controllers/ure_controller/runtime.ini`) and uses an **absolute path**. Restart the simulation after editing. |
| `ensurepip` error during venv creation | Use `python -m venv --without-pip venv`, then activate and run `python -m ensurepip --upgrade`. |
| PowerShell blocks script execution | Run `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned -Force`. |
| `OBSTACLE3 not found` / `can(1) not found` | Make sure you are opening the correct world file (`worlds/ure.wbt`) that contains these DEF nodes. |
