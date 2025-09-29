#!/usr/bin/env python3
"""
Improved Music Sheet Note Extraction using Computer Vision
Uses adaptive thresholding and better line detection
"""

import cv2
import numpy as np
from midiutil import MIDIFile

class ImprovedSheetReader:
    def __init__(self, image_path):
        self.image = cv2.imread(image_path)
        self.gray = cv2.cvtColor(self.image, cv2.COLOR_BGR2GRAY)
        self.height, self.width = self.gray.shape
        self.binary = None
        self.staff_lines = []
        self.notes = []

    def preprocess(self):
        """Enhanced preprocessing with adaptive thresholding"""
        # Use adaptive thresholding for better results
        self.binary = cv2.adaptiveThreshold(
            self.gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C,
            cv2.THRESH_BINARY_INV, 15, 10
        )

        # Denoise
        self.binary = cv2.medianBlur(self.binary, 3)

        return self.binary

    def detect_staff_lines_projection(self):
        """Detect staff lines using horizontal projection"""
        # Horizontal projection
        horizontal_sum = np.sum(self.binary, axis=1)

        # Find peaks in the projection (staff lines)
        threshold = np.max(horizontal_sum) * 0.5
        staff_line_positions = []

        in_line = False
        line_start = 0

        for y in range(len(horizontal_sum)):
            if horizontal_sum[y] > threshold:
                if not in_line:
                    line_start = y
                    in_line = True
            else:
                if in_line:
                    # Take middle of the line
                    staff_line_positions.append((line_start + y) // 2)
                    in_line = False

        # Group lines into staves
        staves = []
        current_staff = []

        for y in staff_line_positions:
            if not current_staff:
                current_staff.append(y)
            else:
                # If lines are close (within 20 pixels), they're part of the same staff
                if y - current_staff[-1] < 20:
                    current_staff.append(y)
                else:
                    if len(current_staff) >= 5:
                        staves.append(current_staff[:5])
                    current_staff = [y]

        if len(current_staff) >= 5:
            staves.append(current_staff[:5])

        self.staff_lines = staves
        return staves

    def detect_note_positions(self):
        """Detect note positions using template matching and blob detection"""
        detected_notes = []

        # Remove staff lines from image
        no_staff = self.binary.copy()
        for staff in self.staff_lines:
            for line_y in staff:
                # Remove horizontal lines
                for x in range(self.width):
                    if line_y > 1 and line_y < self.height - 1:
                        no_staff[line_y-1:line_y+2, x] = 0

        # Use morphological operations to find note heads
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
        closed = cv2.morphologyEx(no_staff, cv2.MORPH_CLOSE, kernel)

        # Find contours
        contours, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        for contour in contours:
            area = cv2.contourArea(contour)

            # Filter by area (note heads are medium-sized)
            if 100 < area < 1000:
                M = cv2.moments(contour)
                if M['m00'] > 0:
                    cx = int(M['m10'] / M['m00'])
                    cy = int(M['m01'] / M['m00'])

                    # Check if it's near a staff
                    staff_idx = self.find_staff_for_position(cy)
                    if staff_idx is not None:
                        pitch = self.calculate_pitch_from_position(cy, staff_idx)
                        detected_notes.append({
                            'x': cx,
                            'y': cy,
                            'staff': staff_idx,
                            'pitch': pitch,
                            'area': area
                        })

        # Sort by x position
        detected_notes.sort(key=lambda n: n['x'])
        self.notes = detected_notes
        return detected_notes

    def find_staff_for_position(self, y):
        """Find which staff a y-position belongs to"""
        for idx, staff in enumerate(self.staff_lines):
            if len(staff) >= 5:
                # Add margin above and below staff
                if staff[0] - 30 <= y <= staff[-1] + 30:
                    return idx
        return None

    def calculate_pitch_from_position(self, y, staff_idx):
        """Calculate MIDI pitch from position on staff"""
        if staff_idx >= len(self.staff_lines):
            return 69  # Default A4

        staff = self.staff_lines[staff_idx]
        if len(staff) < 5:
            return 69

        # Calculate spacing between lines
        line_spacing = (staff[4] - staff[0]) / 4.0

        # For treble clef: bottom line = E4 (MIDI 64)
        # Each line/space up is one note in the scale
        bottom_line = staff[4]

        # Distance from bottom line
        distance = bottom_line - y
        steps = int(round(distance / (line_spacing / 2)))

        # E F G A B C D E scale positions
        note_map = {
            0: 64,   # E4
            1: 65,   # F4
            2: 67,   # G4
            3: 69,   # A4
            4: 71,   # B4
            5: 72,   # C5
            6: 74,   # D5
            7: 76,   # E5
            -1: 62,  # D4
            -2: 60,  # C4
            -3: 59,  # B3
            -4: 57,  # A3
            -5: 55,  # G3
        }

        return note_map.get(steps, 69)  # Default to A4

    def estimate_durations(self):
        """Estimate note durations from horizontal spacing"""
        if not self.notes:
            return []

        durations = []
        x_positions = [n['x'] for n in self.notes]

        # Calculate average spacing
        spacings = []
        for i in range(1, len(x_positions)):
            spacings.append(x_positions[i] - x_positions[i-1])

        avg_spacing = np.mean(spacings) if spacings else 40

        for i in range(len(self.notes)):
            if i < len(self.notes) - 1:
                spacing = self.notes[i+1]['x'] - self.notes[i]['x']
            else:
                spacing = avg_spacing

            # Map spacing to duration
            if spacing < avg_spacing * 0.7:
                duration = 0.5  # Eighth note
            elif spacing < avg_spacing * 1.3:
                duration = 1.0  # Quarter note
            else:
                duration = 2.0  # Half note

            durations.append(duration)

        return durations

    def create_visualization(self):
        """Create visualization of detected elements"""
        vis = self.image.copy()

        # Draw staff lines in green
        for staff in self.staff_lines:
            for line_y in staff:
                cv2.line(vis, (0, line_y), (self.width, line_y), (0, 255, 0), 2)

        # Draw notes in red
        for note in self.notes:
            cv2.circle(vis, (note['x'], note['y']), 10, (0, 0, 255), -1)
            # Add pitch label
            cv2.putText(vis, f"{note['pitch']}",
                       (note['x'] - 15, note['y'] - 15),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 1)

        cv2.imwrite('detection_result.png', vis)
        return vis

    def to_midi(self, filename='extracted.mid'):
        """Convert detected notes to MIDI file"""
        midi = MIDIFile(1)
        track = 0
        channel = 0
        tempo = 120
        volume = 100

        midi.addTempo(track, 0, tempo)

        durations = self.estimate_durations()
        time = 0

        for i, note in enumerate(self.notes):
            pitch = note['pitch']
            duration = durations[i] if i < len(durations) else 1.0

            midi.addNote(track, channel, pitch, time, duration, volume)
            time += duration

        with open(filename, 'wb') as f:
            midi.writeFile(f)

        return filename

    def analyze_sheet(self):
        """Complete analysis pipeline"""
        print("1. Preprocessing image...")
        self.preprocess()

        print("2. Detecting staff lines...")
        staves = self.detect_staff_lines_projection()
        print(f"   Found {len(staves)} staves")

        if staves:
            for i, staff in enumerate(staves):
                print(f"   Staff {i+1}: {len(staff)} lines at y-positions: {staff}")

        print("3. Detecting notes...")
        notes = self.detect_note_positions()
        print(f"   Found {len(notes)} note candidates")

        print("4. Creating visualization...")
        self.create_visualization()

        print("5. Generating MIDI...")
        midi_file = self.to_midi('lac_troi_extracted.mid')

        return {
            'staves': len(staves),
            'notes': len(notes),
            'midi_file': midi_file
        }

def main():
    print("="*50)
    print("Improved Music Sheet Analysis")
    print("="*50)

    reader = ImprovedSheetReader('sheet1.png')
    results = reader.analyze_sheet()

    print("\n" + "="*50)
    print("Results Summary:")
    print(f"- Staves detected: {results['staves']}")
    print(f"- Notes detected: {results['notes']}")
    print(f"- MIDI file: {results['midi_file']}")
    print(f"- Visualization: detection_result.png")

    if reader.notes:
        print("\nFirst 5 notes detected:")
        for note in reader.notes[:5]:
            print(f"  Position: ({note['x']:.0f}, {note['y']:.0f}), Pitch: {note['pitch']}, Staff: {note['staff']}")

if __name__ == '__main__':
    main()