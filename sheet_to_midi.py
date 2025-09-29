#!/usr/bin/env python3
"""
Convert "Lạc trôi" sheet music to MIDI file
"""

from midiutil import MIDIFile
import os

def create_lac_troi_midi():
    midi = MIDIFile(2)  # 2 tracks for melody and chords
    melody_track = 0
    chord_track = 1
    channel = 0
    tempo = 120
    volume = 100

    midi.addTempo(melody_track, 0, tempo)
    midi.addTempo(chord_track, 0, tempo)
    midi.addProgramChange(melody_track, channel, 0, 0)  # Piano for melody
    midi.addProgramChange(chord_track, channel + 1, 0, 0)  # Piano for chords

    note_map = {
        'C': 60, 'D': 62, 'E': 64, 'F': 65, 'G': 67, 'A': 69, 'B': 71,
        'C#': 61, 'D#': 63, 'F#': 66, 'G#': 68, 'A#': 70,
        'Db': 61, 'Eb': 63, 'Gb': 66, 'Ab': 68, 'Bb': 70
    }

    def add_note(pitch_name, octave_shift, start_time, duration, track_num=melody_track):
        if pitch_name in note_map:
            pitch = note_map[pitch_name] + (octave_shift * 12)
            ch = channel if track_num == melody_track else channel + 1
            midi.addNote(track_num, ch, pitch, start_time, duration, volume)

    def add_chord(notes, start_time, duration):
        for note_name, octave_shift in notes:
            add_note(note_name, octave_shift, start_time, duration, chord_track)

    time = 0

    # Bar 1-4 (Am - Em - Am - Em pattern)
    # "Lạc trôi" melody
    melody_bars_1_4 = [
        ('A', 0, 1), ('C', 1, 0.5), ('A', 0, 0.5),
        ('A', 0, 0.5), ('G', 0, 0.5), ('A', 0, 0.5), ('A', 0, 0.5),
        ('A', 0, 0.5), ('A', 0, 0.5), ('C', 1, 0.5), ('A', 0, 0.5),
        ('C', 1, 2), ('G', 0, 1), ('A', 0, 0.5), ('A', 0, 0.5),
        ('A', 0, 0.5), ('A', 0, 0.5), ('C', 1, 0.5), ('G', 0, 0.5),
        ('G', 0, 2), ('G', 0, 1), ('A', 0, 0.5), ('A', 0, 0.5),
        ('A', 0, 0.5), ('A', 0, 0.5), ('C', 1, 0.5), ('G', 0, 0.5),
        ('G', 0, 2)
    ]

    for note, octave, duration in melody_bars_1_4:
        add_note(note, octave, time, duration)
        time += duration

    # Bar 8-12 (Am - Em pattern with lyrics)
    # "Người theo hương hoa mây mù giăng lối"
    melody_bars_8_12 = [
        ('G', 0, 1), ('E', 0, 0.5), ('A', 0, 0.5),
        ('A', 0, 0.5), ('A', 0, 0.5), ('A', 0, 0.5), ('A', 0, 0.5),
        ('G', 0, 0.5), ('A', 0, 0.5), ('G', 0, 0.5), ('A', 0, 0.5),
        ('A', 0, 0.5), ('A', 0, 0.5), ('A', 0, 0.5), ('A', 0, 0.5),
        ('A', 0, 0.5), ('A', 0, 0.5), ('A', 0, 0.5), ('G', 0, 0.5),
        ('G', 0, 1), ('E', 0, 0.5), ('A', 0, 0.5)
    ]

    for note, octave, duration in melody_bars_8_12:
        add_note(note, octave, time, duration)
        time += duration

    # Bar 13-17 (D7sus2 - Em - Am pattern)
    # "Đơn côi mình ta vấn vương hồi ức"
    melody_bars_13_17 = [
        ('D', 1, 0.5), ('A', 0, 0.5), ('G', 0, 1),
        ('A', 0, 0.5), ('C', 1, 0.5), ('A', 0, 0.5), ('A', 0, 0.5),
        ('A', 0, 0.5), ('A', 0, 0.5), ('A', 0, 0.5), ('A', 0, 0.5),
        ('C', 1, 2), ('A', 0, 0.5), ('A', 0, 0.5),
        ('A', 0, 0.5), ('A', 0, 0.5), ('A', 0, 0.5), ('A', 0, 0.5),
        ('C', 1, 0.5), ('A', 0, 0.5), ('A', 0, 0.5), ('A', 0, 0.5)
    ]

    for note, octave, duration in melody_bars_13_17:
        add_note(note, octave, time, duration)
        time += duration

    # Bar 18-22 (Em - D7sus2 pattern)
    # "Trong men say chiều mưa buồn"
    melody_bars_18_22 = [
        ('G', 0, 0.5), ('A', 0, 0.5), ('A', 0, 0.5), ('C', 1, 0.5),
        ('A', 0, 0.5), ('A', 0, 0.5), ('A', 0, 0.5), ('A', 0, 0.5),
        ('A', 0, 0.5), ('C', 1, 0.5), ('A', 0, 0.5), ('G', 0, 0.5),
        ('E', 0, 0.5), ('G', 0, 0.5), ('A', 0, 0.5), ('G', 0, 0.5),
        ('G', 0, 1), ('E', 0, 0.5), ('A', 0, 0.5),
        ('A', 0, 0.5), ('A', 0, 0.5), ('A', 0, 0.5), ('A', 0, 0.5)
    ]

    for note, octave, duration in melody_bars_18_22:
        add_note(note, octave, time, duration)
        time += duration

    # Bar 23-27 (Em - Am - G pattern)
    # "Đường xưa nơi cố nhân từ giã biệt li"
    melody_bars_23_27 = [
        ('A', 0, 1), ('G', 0, 1), ('G', 0, 1), ('G', 0, 1),
        ('A', 0, 0.5), ('A', 0, 0.5), ('A', 0, 0.5), ('A', 0, 0.5),
        ('A', 0, 0.5), ('C', 1, 0.5), ('A', 0, 0.5), ('G', 0, 0.5),
        ('A', 0, 0.5), ('A', 0, 0.5), ('A', 0, 0.5), ('A', 0, 0.5),
        ('A', 0, 0.5), ('A', 0, 0.5), ('A', 0, 0.5), ('E', 0, 0.5),
        ('G', 0, 0.5), ('A', 0, 0.5)
    ]

    for note, octave, duration in melody_bars_23_27:
        add_note(note, octave, time, duration)
        time += duration

    # Add chord accompaniment
    chord_time = 0
    chord_duration = 4

    # Am chord
    add_chord([('A', -1), ('C', 0), ('E', 0)], chord_time, chord_duration)
    chord_time += chord_duration

    # Em chord
    add_chord([('E', -1), ('G', 0), ('B', 0)], chord_time, chord_duration)
    chord_time += chord_duration

    # Am chord
    add_chord([('A', -1), ('C', 0), ('E', 0)], chord_time, chord_duration)
    chord_time += chord_duration

    # Em chord
    add_chord([('E', -1), ('G', 0), ('B', 0)], chord_time, chord_duration)
    chord_time += chord_duration

    # G chord
    add_chord([('G', -1), ('B', 0), ('D', 0)], chord_time, chord_duration)

    output_file = 'lac_troi.mid'
    with open(output_file, 'wb') as midi_file:
        midi.writeFile(midi_file)

    return output_file

if __name__ == '__main__':
    print("Converting 'Lạc trôi' sheet music to MIDI...")
    output = create_lac_troi_midi()
    print(f"MIDI file created: {output}")
    print(f"File location: {os.path.abspath(output)}")