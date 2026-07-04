# Subway Surfers Hand Gesture Controller

A Python project that controls **Subway Surfers** using **hand gestures** detected through a webcam.  
This project uses **OpenCV** and **MediaPipe** for hand tracking and gesture recognition.

## Features
- Control Subway Surfers using hand gestures
- Real-time hand detection through webcam
- Gesture-based game actions like jump, move left, move right, and slide
- Built with Python, OpenCV, and MediaPipe

## Technologies Used
- Python
- OpenCV
- MediaPipe
- PyAutoGUI

## How It Works
The webcam captures the player's hand movements.  
The program detects the hand landmarks using MediaPipe and maps specific gestures to Subway Surfers controls.

## Example Gesture Controls
- Move hand left → Move Left
- Move hand right → Move Right
- Move hand up → Jump
- Move hand down → Slide

## Project Structure
Subway-Surfers-Hand-GestureController/
│── main.py
│── run.bat
│── .gitignore
│── README.md

## Installation

### 1. Clone the repository
```bash
git clone https://github.com/vanshganvit22-debug/Subway-Surfers-Hand-GestureController.git
cd Subway-Surfers-Hand-GestureController
