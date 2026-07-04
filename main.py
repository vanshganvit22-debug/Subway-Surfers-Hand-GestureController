import cv2
import mediapipe as mp
import pyautogui
import time
from collections import deque
import threading
import numpy as np

# Set pyautogui safety features and speed
pyautogui.PAUSE = 0.0
pyautogui.FAILSAFE = True  # Move mouse to top-left corner of the screen to abort the script

# Configuration Parameters
SWIPE_THRESHOLD_X = 0.06  # Reduced from 0.08 to increase sensitivity and speed
SWIPE_THRESHOLD_Y = 0.07  # Reduced from 0.09
COOLDOWN_TIME = 0.30      # Reduced from 0.35 to allow faster consecutive moves
HISTORY_LEN = 6           # Reduced from 8 to register swipes faster (shorter window)
TRAIL_LEN = 15            # Number of trail points for visualization

# MediaPipe Hand Tracking Setup
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7
)

# Deques for tracking coordinates
history_index = deque(maxlen=HISTORY_LEN)  # Tracks index finger X coordinates
history_palm = deque(maxlen=HISTORY_LEN)   # Tracks palm center Y coordinates
trail = deque(maxlen=TRAIL_LEN)            # Visual trail

# State Variables
cooldown_until = 0
last_action = "NONE"
last_action_time = 0

def press_key_async(key):
    """
    Simulates a keyboard press by holding it down for 80ms in a separate thread.
    This prevents the main UI thread from lagging while ensuring the browser registers the key.
    """
    def run():
        try:
            pyautogui.keyDown(key)
            time.sleep(0.08)
            pyautogui.keyUp(key)
        except Exception as e:
            print(f"Error simulating key: {e}")
    threading.Thread(target=run, daemon=True).start()

def draw_hud(frame, width, height, active_action, action_time, status_text, fps):
    """
    Draws a translucent dashboard overlay with system status messages
    and sleek navigation chevrons around the borders.
    """
    # 1. Header & Footer translucent panels
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (width, 60), (20, 20, 20), -1)          # Header panel
    cv2.rectangle(overlay, (0, height - 60), (width, height), (20, 20, 20), -1)  # Footer panel
    cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)

    # 2. Text information overlay (Header & Footer)
    # Header title
    cv2.putText(frame, "SUBWAY SURFERS CONTROLLER", (20, 38), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)
    
    # FPS counter on top right
    cv2.putText(frame, f"FPS: {fps:.1f}", (width - 140, 38), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)
    
    # Status styling
    status_color = (0, 255, 0)  # Green default (Ready)
    if "COOLDOWN" in status_text:
        status_color = (0, 255, 255)  # Yellow
    elif "NO HAND" in status_text:
        status_color = (0, 0, 255)  # Red
        
    cv2.putText(frame, f"STATUS: {status_text}", (20, height - 22), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, status_color, 2, cv2.LINE_AA)
                
    # Last Action Info (lights up neon cyan on activity)
    current_time = time.time()
    is_active = (current_time - action_time) < 0.25
    action_color = (255, 255, 0) if is_active else (255, 255, 255)
    cv2.putText(frame, f"LAST KEY: {active_action}", (width - 240, height - 22), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, action_color, 2, cv2.LINE_AA)

    # 3. Draw minimalist navigation chevrons on the screen borders
    # Define arrow properties (active vs inactive)
    arrow_styles = {}
    for action in ['UP', 'DOWN', 'LEFT', 'RIGHT']:
        if is_active and active_action == action:
            arrow_styles[action] = {'color': (255, 255, 0), 'thickness': 4}  # Neon Cyan
        else:
            arrow_styles[action] = {'color': (100, 100, 100), 'thickness': 2}  # Muted Grey

    # Draw UP arrow (JUMP)
    style = arrow_styles['UP']
    cv2.line(frame, (width // 2, 120), (width // 2 - 15, 135), style['color'], style['thickness'], cv2.LINE_AA)
    cv2.line(frame, (width // 2, 120), (width // 2 + 15, 135), style['color'], style['thickness'], cv2.LINE_AA)

    # Draw DOWN arrow (ROLL)
    style = arrow_styles['DOWN']
    cv2.line(frame, (width // 2, height - 120), (width // 2 - 15, height - 135), style['color'], style['thickness'], cv2.LINE_AA)
    cv2.line(frame, (width // 2, height - 120), (width // 2 + 15, height - 135), style['color'], style['thickness'], cv2.LINE_AA)

    # Draw LEFT arrow (LEFT)
    style = arrow_styles['LEFT']
    cv2.line(frame, (120, height // 2), (135, height // 2 - 15), style['color'], style['thickness'], cv2.LINE_AA)
    cv2.line(frame, (120, height // 2), (135, height // 2 + 15), style['color'], style['thickness'], cv2.LINE_AA)

    # Draw RIGHT arrow (RIGHT)
    style = arrow_styles['RIGHT']
    cv2.line(frame, (width - 120, height // 2), (width - 135, height // 2 - 15), style['color'], style['thickness'], cv2.LINE_AA)
    cv2.line(frame, (width - 120, height // 2), (width - 135, height // 2 + 15), style['color'], style['thickness'], cv2.LINE_AA)

    # 4. Small guide labels next to chevrons
    label_color = (140, 140, 140)
    cv2.putText(frame, "JUMP", (width // 2 - 18, 153), cv2.FONT_HERSHEY_SIMPLEX, 0.4, label_color, 1, cv2.LINE_AA)
    cv2.putText(frame, "ROLL", (width // 2 - 18, height - 147), cv2.FONT_HERSHEY_SIMPLEX, 0.4, label_color, 1, cv2.LINE_AA)
    cv2.putText(frame, "LEFT", (105, height // 2 + 30), cv2.FONT_HERSHEY_SIMPLEX, 0.4, label_color, 1, cv2.LINE_AA)
    cv2.putText(frame, "RIGHT", (width - 145, height // 2 + 30), cv2.FONT_HERSHEY_SIMPLEX, 0.4, label_color, 1, cv2.LINE_AA)

def main():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: Could not open webcam index 0. Trying index 1...")
        cap = cv2.VideoCapture(1)
        if not cap.isOpened():
            print("Error: Could not open any webcam. Exiting...")
            return

    # Set frame dimensions to 640x480 for ideal speed and response resolution
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    prev_frame_time = time.time()
    
    global cooldown_until, last_action, last_action_time
    
    print("\n=======================================================")
    print("      SUBWAY SURFERS HAND GESTURE CONTROLLER LOADED    ")
    print("=======================================================")
    print("Instructions:")
    print("1. Open: https://poki.com/en/g/subway-surfers")
    print("2. Click on the browser window to focus the game.")
    print("3. Hold your hand up in view of the webcam.")
    print("4. Swipe controls: Index finger LEFT/RIGHT, whole fist (palm) UP/DOWN.")
    print("5. Emergency Abort: Move mouse cursor to top-left corner.")
    print("6. Exit Program: Press 'q' key in the camera window.")
    print("=======================================================\n")

    try:
        while cap.isOpened():
            success, frame = cap.read()
            if not success:
                print("Ignoring empty camera frame.")
                continue

            # Calculate FPS
            current_frame_time = time.time()
            fps = 1 / (current_frame_time - prev_frame_time) if (current_frame_time - prev_frame_time) > 0 else 0.0
            prev_frame_time = current_frame_time

            # Flip the frame horizontally for mirrored feedback
            frame = cv2.flip(frame, 1)
            height, width = frame.shape[:2]

            # Convert BGR frame to RGB for MediaPipe processing
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            rgb_frame.flags.writeable = False
            
            # Process hand landmarks
            results = hands.process(rgb_frame)
            
            # Set image back to writeable
            rgb_frame.flags.writeable = True

            current_time = time.time()
            status_text = "READY"
            
            # Check cooldown status
            if current_time < cooldown_until:
                status_text = f"COOLDOWN ({cooldown_until - current_time:.2f}s)"

            if results.multi_hand_landmarks:
                # Track the primary hand detected
                hand_landmarks = results.multi_hand_landmarks[0]
                
                # Draw hand connection lines (Cyan cyberpunk look)
                for connection in mp_hands.HAND_CONNECTIONS:
                    start_idx, end_idx = connection
                    pt1 = hand_landmarks.landmark[start_idx]
                    pt2 = hand_landmarks.landmark[end_idx]
                    
                    x1, y1 = int(pt1.x * width), int(pt1.y * height)
                    x2, y2 = int(pt2.x * width), int(pt2.y * height)
                    
                    cv2.line(frame, (x1, y1), (x2, y2), (255, 255, 0), 2, cv2.LINE_AA)

                # Draw joint nodes (Neon magenta), index tip (landmark 8), and palm center (landmark 9)
                index_tip = None
                palm_center = None
                cx_idx, cy_idx = 0, 0
                cx_palm, cy_palm = 0, 0
                for idx, lm in enumerate(hand_landmarks.landmark):
                    lm_x, lm_y = int(lm.x * width), int(lm.y * height)
                    if idx == 8:
                        index_tip = lm
                        cx_idx, cy_idx = lm_x, lm_y
                        # Highlight index tip (Orange)
                        cv2.circle(frame, (cx_idx, cy_idx), 8, (0, 165, 255), -1, cv2.LINE_AA)
                        cv2.circle(frame, (cx_idx, cy_idx), 12, (0, 165, 255), 2, cv2.LINE_AA)
                    elif idx == 9:
                        palm_center = lm
                        cx_palm, cy_palm = lm_x, lm_y
                        # Highlight palm center (Glowing Cyan)
                        cv2.circle(frame, (cx_palm, cy_palm), 10, (255, 255, 0), -1, cv2.LINE_AA)
                        cv2.circle(frame, (cx_palm, cy_palm), 14, (255, 255, 255), 2, cv2.LINE_AA)
                    else:
                        cv2.circle(frame, (lm_x, lm_y), 5, (255, 0, 180), -1, cv2.LINE_AA)

                # Track position history and draw action trail
                if index_tip and palm_center:
                    history_index.append(index_tip.x)
                    history_palm.append(palm_center.y)
                    trail.append((cx_idx, cy_idx))  # Trail follows index finger tip
                    
                    # Swipe detection logic (only if cooldown has expired)
                    if current_time >= cooldown_until:
                        triggered = False
                        action = None
                        key = None
                        
                        # 1. Check horizontal swipe (using index finger X history)
                        if len(history_index) == HISTORY_LEN:
                            dx = history_index[-1] - history_index[0]
                            if abs(dx) > SWIPE_THRESHOLD_X:
                                if dx > 0:
                                    action = "RIGHT"
                                    key = "right"
                                else:
                                    action = "LEFT"
                                    key = "left"
                                triggered = True
                                
                        # 2. Check vertical swipe (using palm center Y history)
                        if not triggered and len(history_palm) == HISTORY_LEN:
                            dy = history_palm[-1] - history_palm[0]
                            if abs(dy) > SWIPE_THRESHOLD_Y:
                                if dy > 0:
                                    action = "DOWN"
                                    key = "down"
                                else:
                                    action = "UP"
                                    key = "up"
                                triggered = True
                                
                        if triggered:
                            press_key_async(key)
                            last_action = action
                            last_action_time = current_time
                            cooldown_until = current_time + COOLDOWN_TIME
                            history_index.clear()
                            history_palm.clear()
                            status_text = f"COOLDOWN ({COOLDOWN_TIME:.2f}s)"
            else:
                # Clear lists when hand is lost to prevent erratic movements on return
                history_index.clear()
                history_palm.clear()
                trail.clear()
                status_text = "NO HAND DETECTED"
                
                # Help text on screen center
                cv2.putText(frame, "PLACE HAND IN VIEW", (width // 2 - 140, height // 2),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2, cv2.LINE_AA)

            # Draw glowing trail
            if len(trail) > 1:
                for i in range(1, len(trail)):
                    thickness = int(1 + (i / len(trail)) * 5)
                    color_val = int((i / len(trail)) * 255)
                    cv2.line(frame, trail[i-1], trail[i], (0, color_val, 255), thickness, cv2.LINE_AA)

            # Draw UI Panels and Buttons
            draw_hud(frame, width, height, last_action, last_action_time, status_text, fps)

            # Draw webcam stream window
            cv2.imshow('Subway Surfers Gesture Controller', frame)
            
            # Press 'q' key to quit
            if cv2.waitKey(5) & 0xFF == ord('q'):
                break
                
    finally:
        cap.release()
        cv2.destroyAllWindows()
        hands.close()
        print("\n=======================================================")
        print("         CONTROLLER TERMINATED GRACEFULLY. BYE!        ")
        print("=======================================================")

if __name__ == '__main__':
    main()
