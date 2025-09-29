#!/usr/bin/env python3
"""
Computer Vision-based Music Sheet Note Extraction
Extracts notes from sheet music image and converts to MIDI
"""

import cv2
import numpy as np
from PIL import Image
import matplotlib.pyplot as plt
from midiutil import MIDIFile
import os
from collections import defaultdict

class SheetMusicReader:
    def __init__(self, image_path):
        self.image_path = image_path
        self.image = cv2.imread(image_path)
        self.gray = cv2.cvtColor(self.image, cv2.COLOR_BGR2GRAY)
        self.binary = None
        self.staff_lines = []
        self.notes = []
        self.note_positions = []

    def preprocess(self):
        """Preprocess image for better detection"""
        _, self.binary = cv2.threshold(self.gray, 127, 255, cv2.THRESH_BINARY_INV)

        # Remove noise
        kernel = np.ones((3,3), np.uint8)
        self.binary = cv2.morphologyEx(self.binary, cv2.MORPH_CLOSE, kernel)

        return self.binary

    def detect_staff_lines(self):
        """Detect horizontal staff lines using Hough transform"""
        edges = cv2.Canny(self.gray, 50, 150, apertureSize=3)

        # Horizontal kernel for staff lines
        horizontal_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (40, 1))
        detect_horizontal = cv2.morphologyEx(self.binary, cv2.MORPH_OPEN, horizontal_kernel, iterations=2)

        # Find contours of horizontal lines
        contours, _ = cv2.findContours(detect_horizontal, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        # Get y-coordinates of staff lines
        staff_y_positions = []
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            if w > self.image.shape[1] * 0.5:  # Staff lines should be at least half the width
                staff_y_positions.append(y)

        # Sort and group staff lines into staves (5 lines each)
        staff_y_positions.sort()

        # Group lines that are close together (staff systems)
        staves = []
        current_staff = []

        for i, y in enumerate(staff_y_positions):
            if not current_staff:
                current_staff.append(y)
            else:
                if y - current_staff[-1] < 15:  # Lines within a staff are close
                    current_staff.append(y)
                else:
                    if len(current_staff) >= 4:  # A staff should have at least 4-5 lines
                        staves.append(current_staff[:5])  # Take first 5 lines
                    current_staff = [y]

        if len(current_staff) >= 4:
            staves.append(current_staff[:5])

        self.staff_lines = staves
        return staves

    def detect_notes(self):
        """Detect note heads using contour detection"""
        # Create a copy for note detection
        notes_img = self.binary.copy()

        # Remove staff lines for better note detection
        for staff in self.staff_lines:
            for line_y in staff:
                cv2.line(notes_img, (0, line_y), (self.image.shape[1], line_y), 0, 2)

        # Find note-like objects using morphological operations
        note_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
        notes_img = cv2.morphologyEx(notes_img, cv2.MORPH_CLOSE, note_kernel)

        # Find contours
        contours, _ = cv2.findContours(notes_img, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        detected_notes = []

        for contour in contours:
            area = cv2.contourArea(contour)
            if 50 < area < 500:  # Filter by size
                x, y, w, h = cv2.boundingRect(contour)
                aspect_ratio = float(w) / h

                # Note heads are roughly circular/elliptical
                if 0.5 < aspect_ratio < 2.0:
                    # Find which staff this note belongs to
                    staff_idx = self.find_staff_for_note(y + h/2)
                    if staff_idx is not None:
                        note_info = {
                            'x': x + w/2,
                            'y': y + h/2,
                            'staff': staff_idx,
                            'pitch': self.calculate_pitch(y + h/2, staff_idx)
                        }
                        detected_notes.append(note_info)

        # Sort notes by x position (left to right)
        detected_notes.sort(key=lambda n: n['x'])
        self.notes = detected_notes
        return detected_notes

    def find_staff_for_note(self, y_pos):
        """Find which staff a note belongs to based on y position"""
        for idx, staff in enumerate(self.staff_lines):
            if len(staff) >= 2:
                if staff[0] - 20 <= y_pos <= staff[-1] + 20:
                    return idx
        return None

    def calculate_pitch(self, y_pos, staff_idx):
        """Calculate MIDI pitch based on note position on staff"""
        if staff_idx >= len(self.staff_lines):
            return 60  # Default to middle C

        staff = self.staff_lines[staff_idx]
        if len(staff) < 5:
            return 60

        # Calculate line spacing
        line_spacing = (staff[-1] - staff[0]) / 4
        space_height = line_spacing / 2

        # Define note positions (treble clef)
        # Bottom line = E4, space = F4, line = G4, etc.
        base_pitch = 64  # E4 in MIDI

        # Find position relative to bottom line
        bottom_line = staff[-1]
        position_from_bottom = (bottom_line - y_pos) / space_height

        # Each position (line or space) is a step in the scale
        pitch_offset = int(round(position_from_bottom))

        # Map to diatonic scale (C D E F G A B)
        scale = [0, 2, 4, 5, 7, 9, 11]  # Major scale intervals
        octave_offset = (pitch_offset // 7) * 12
        note_in_scale = pitch_offset % 7

        final_pitch = base_pitch + octave_offset
        if 0 <= note_in_scale < len(scale):
            final_pitch += scale[note_in_scale]

        return max(21, min(108, final_pitch))  # Clamp to valid MIDI range

    def detect_chords(self):
        """Detect chord symbols from the sheet"""
        # Look for text regions above the staff
        chord_regions = []

        # Simple approach: look for text-like regions above first staff
        if self.staff_lines:
            first_staff_top = self.staff_lines[0][0]
            roi = self.binary[max(0, first_staff_top - 100):first_staff_top, :]

            # Find connected components that might be chord symbols
            contours, _ = cv2.findContours(roi, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

            for contour in contours:
                x, y, w, h = cv2.boundingRect(contour)
                if 10 < w < 100 and 10 < h < 50:  # Reasonable size for chord symbols
                    chord_regions.append({
                        'x': x + w/2,
                        'y': y + first_staff_top - 100,
                        'bbox': (x, y, w, h)
                    })

        return chord_regions

    def visualize_detection(self, output_path='detected_notes.png'):
        """Visualize detected staff lines and notes"""
        vis_image = self.image.copy()

        # Draw staff lines
        for staff in self.staff_lines:
            for line_y in staff:
                cv2.line(vis_image, (0, line_y), (self.image.shape[1], line_y), (0, 255, 0), 1)

        # Draw detected notes
        for note in self.notes:
            cv2.circle(vis_image, (int(note['x']), int(note['y'])), 8, (255, 0, 0), 2)
            cv2.putText(vis_image, str(note['pitch']),
                       (int(note['x'] - 10), int(note['y'] - 10)),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 0, 0), 1)

        cv2.imwrite(output_path, vis_image)
        return vis_image

    def extract_rhythm(self):
        """Estimate rhythm based on horizontal spacing"""
        if not self.notes:
            return []

        rhythms = []
        prev_x = self.notes[0]['x']

        for note in self.notes:
            spacing = note['x'] - prev_x

            # Estimate duration based on spacing
            if spacing < 20:
                duration = 0.25  # Sixteenth note
            elif spacing < 40:
                duration = 0.5   # Eighth note
            elif spacing < 80:
                duration = 1.0   # Quarter note
            else:
                duration = 2.0   # Half note

            rhythms.append(duration)
            prev_x = note['x']

        return rhythms

    def to_midi(self, output_file='extracted_notes.mid'):
        """Convert detected notes to MIDI"""
        midi = MIDIFile(1)
        track = 0
        channel = 0
        tempo = 120
        volume = 100

        midi.addTempo(track, 0, tempo)

        time = 0
        rhythms = self.extract_rhythm()

        for i, note in enumerate(self.notes):
            duration = rhythms[i] if i < len(rhythms) else 1.0
            midi.addNote(track, channel, note['pitch'], time, duration, volume)
            time += duration

        with open(output_file, 'wb') as f:
            midi.writeFile(f)

        return output_file

def main():
    print("Extracting notes from sheet music using computer vision...")

    # Initialize reader
    reader = SheetMusicReader('sheet1.png')

    # Process image
    print("Preprocessing image...")
    reader.preprocess()

    print("Detecting staff lines...")
    staves = reader.detect_staff_lines()
    print(f"Found {len(staves)} staves with {sum(len(s) for s in staves)} staff lines")

    print("Detecting notes...")
    notes = reader.detect_notes()
    print(f"Detected {len(notes)} notes")

    # Visualize results
    print("Creating visualization...")
    reader.visualize_detection()

    # Convert to MIDI
    print("Converting to MIDI...")
    midi_file = reader.to_midi('lac_troi_cv.mid')

    print(f"\nResults:")
    print(f"- Visualization saved to: detected_notes.png")
    print(f"- MIDI file created: {midi_file}")
    print(f"- Total notes extracted: {len(notes)}")

    # Print first few notes for verification
    if notes:
        print("\nFirst 10 detected notes (x, y, pitch):")
        for note in notes[:10]:
            print(f"  x={note['x']:.1f}, y={note['y']:.1f}, pitch={note['pitch']}")

if __name__ == '__main__':
    main()