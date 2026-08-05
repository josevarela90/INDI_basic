# INDI — LLM-Enabled Campus Guide Robot

[![ROS 1](https://img.shields.io/badge/ROS-1-22314E.svg)](https://www.ros.org/)
[![Platform](https://img.shields.io/badge/platform-NVIDIA%20Jetson%20Nano-76B900.svg)](#hardware)
[![Language](https://img.shields.io/badge/language-Python%20%7C%20C%2B%2B%20%7C%20Arduino-blue.svg)](#repository-structure)
[![Research software](https://img.shields.io/badge/status-research%20prototype-orange.svg)](#limitations-and-safety)

<p align="center">
  <img src="assets/animations/indi_interaction_states.gif" width="520" alt="Animated INDI interface states">
</p>

INDI is a mobile service robot developed to provide visitors with information
about laboratories and academic programs at the Technology, Innovation, and
Entrepreneurship Campus of Universidad Tecnológica Indoamérica. The platform
combines Spanish speech interaction, synthesized responses, an 8-inch
interactive display, expressive visual states, head motion, a tracked mobile
base, ROS 1 coordination, serial communication, encoder feedback, and embedded
PID wheel-speed control.

> **Research release:** this repository preserves the implementation used in the
> associated engineering evaluation. It is not a certified autonomous navigation
> or unattended public-service product.

<p align="center">
  <img src="assets/images/indi_evolution.png" width="900" alt="Evolution from CAD concept to current INDI prototype">
</p>

## Video demonstration

[![Watch the INDI robot demonstration](assets/images/video_thumbnail.jpg)](https://www.youtube.com/shorts/-ZNSN0YCx-U)

Click the image to open the YouTube Short.

## Key capabilities

- Spanish wake-word and speech interaction.
- LLM-assisted answers and text-to-speech output.
- Touchscreen status, text feedback, and animated facial states.
- Restricted ROS command interface (`stop`, predefined guide route, return).
- Differential-drive conversion for the tracked base.
- Serial Jetson–Arduino bridge at 115200 bit/s.
- Independent encoder-based PID control for both DC motors.
- Camera recording for documentation only; images are not processed by the robot.
- Reproducible anonymized motion, voice, latency, and user-study datasets.

## Hardware

| Subsystem | Component |
|---|---|
| High-level computer | NVIDIA Jetson Nano |
| Low-level controller | Arduino Uno |
| Locomotion | 2 × DFRobot FIT0521 12 V DC motors with encoders and tracks |
| Display | EVICIV 8-inch touchscreen |
| Head actuation | DS3230 digital servo |
| Audio | Microphone and 12 W speaker |
| Power | 2 × 4S 2.2 Ah LiPo batteries with 12 V regulation |
| Camera | USB webcam used only for recording |

## Software architecture

```mermaid
flowchart LR
    U[Visitor: voice or touch] --> UI[Kivy HRI application]
    UI --> ASR[Speech recognition]
    UI --> LLM[LLM dialogue and TTS]
    UI -->|Int32 /indi_command| R[ROS route controller]
    R -->|Twist /cmd_vel| B[ROS serial base node]
    B -->|USB serial| A[Arduino Uno]
    A --> P[Dual PID motor control]
    P --> M[Tracked mobile base]
    A -->|wheel feedback| B
    C[Webcam] -. recording only .-> S[Storage]
```

Detailed information is available in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Repository structure

```text
.
├── assets/                    # Photos, clickable video thumbnail, interface GIF
├── data/
│   ├── raw/                   # Original anonymized workbook
│   └── processed/             # Normalized CSV files and summary tables
├── docs/                      # Architecture, hardware, data and safety notes
├── firmware/robot_oruga/      # Arduino motor/encoder/PID firmware
├── software/
│   ├── hri_app/               # Sanitized Kivy + voice + LLM + ROS application
│   └── ros1_ws/src/           # Minimal ROS 1 catkin workspace
├── scripts/                   # Data export and repository validation
├── tests/                     # Data-integrity tests
├── third_party/PID_v1/        # Supplied external Arduino PID dependency
└── archive/                   # Original development variants for provenance
```

## Quick start

### 1. Clone and configure

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd INDI-campus-guide-robot
cp .env.example .env
# Edit .env, then load it into the current shell:
set -a; source .env; set +a
```

Never commit a real API key.

### 2. Install host dependencies

Target environment: Ubuntu on NVIDIA Jetson Nano with ROS 1 and Python 3.

```bash
sudo apt update
sudo apt install -y python3-pip python3-pyaudio mpg123 libboost-system-dev
python3 -m pip install -r requirements.txt
```

Kivy and PyAudio installation can require platform-specific packages on Jetson.
See [`docs/INSTALLATION.md`](docs/INSTALLATION.md).

### 3. Build the ROS workspace

```bash
cd software/ros1_ws
catkin_make
source devel/setup.bash
roslaunch oruga_control oruga_bringup.launch port:=/dev/ttyACM0
```

### 4. Run the HRI application

In another sourced ROS terminal:

```bash
cd software/hri_app
python3 indi_hri_app.py
```

### 5. Export or validate data

```bash
python3 scripts/export_data.py
python3 scripts/validate_repository.py
pytest -q
```

## Experimental dataset snapshot

- Robot mass: 2.37 kg.
- Dimensions: 39 × 27 × 69.5 cm.
- Continuous operation in the recorded test: 27 min to the predefined voltage threshold.
- Motion tests: 10 repetitions per command.
- Voice tests: 20 interactions across quiet and conversational-noise conditions.
- User evaluation: 13 anonymized participants and 20 assigned tasks.

See [`data/README.md`](data/README.md) for definitions and interpretation limits.

## Security and credentials

The original development archive contained an API-key file. It is intentionally
excluded from this repository. The canonical application reads
`OPENAI_API_KEY` from the environment. The previously exposed credential should
be revoked and replaced before running or publishing the project.

## Limitations and safety

- Navigation uses predefined motion behaviors; the current release does not
  implement SLAM or general autonomous path planning.
- The camera is not used for perception or obstacle detection.
- Speech performance degrades with nearby conversation.
- The motor controller must be tested with the tracks lifted before floor use.
- A physical emergency stop, collision sensing, and supervised testing are
  recommended before operation around visitors.

Read [`docs/SAFETY.md`](docs/SAFETY.md) before operating the platform.

## Citation

Use the metadata in [`CITATION.cff`](CITATION.cff). Update the `repository-code`
and publication DOI fields when they become available.

## Authors

- José Varela-Aldás — Universidad Tecnológica Indoamérica
- Christian P. Carvajal — Universidad Tecnológica Indoamérica
- Josué Cadena — Universidad Tecnológica Indoamérica
- Carolina del Valle-Soto — Universidad Panamericana

## Acknowledgments

The authors thank Universidad Indoamérica for supporting this research through
the project “Tecnologías de la Industria 4.0 en Educación, Salud, Empresa e
Industria”.

## License status

No open-source license has been granted in this prepared package. See
[`LICENSE`](LICENSE) and confirm institutional intellectual-property and
third-party dependency terms before making the repository public.
