import re
import os
import glob
from datetime import timedelta

def parse_time(time_str):
    """
    Parses an SRT time string 'HH:MM:SS,ms' and returns a timedelta object.
    """
    match = re.match(r'(\d{2}):(\d{2}):(\d{2}),(\d{3})', time_str)
    if match:
        hours, minutes, seconds, milliseconds = map(int, match.groups())
        return timedelta(hours=hours, minutes=minutes, seconds=seconds, milliseconds=milliseconds)
    return None

def parse_simple_time(time_str):
    """
    Parses a time string 'HH:MM:SS' and returns a timedelta object.
    """
    match = re.match(r'(\d{2}):(\d{2}):(\d{2})', time_str)
    if match:
        hours, minutes, seconds = map(int, match.groups())
        return timedelta(hours=hours, minutes=minutes, seconds=seconds)
    print(f"Warning: Could not parse simple time '{time_str}'")
    return None

def format_time(td_object):
    """
    Formats a timedelta object into an SRT time string 'HH:MM:SS,ms'.
    """
    total_seconds = td_object.total_seconds()
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    milliseconds = td_object.microseconds // 1000
    return f"{int(hours):02d}:{int(minutes):02d}:{int(seconds):02d},{int(milliseconds):03d}"

def parse_srt_file(file_path):
    """
    Parses an SRT file and yields subtitle blocks as dictionaries.
    Each dictionary contains 'start', 'end', and 'text'.
    """
    try:
        with open(file_path, 'r', encoding='utf-8-sig') as f:
            content = f.read()
    except FileNotFoundError:
        print(f"Error: File not found at {file_path}")
        return
    except Exception as e:
        print(f"Error reading file {file_path}: {e}")
        return

    subtitle_blocks = content.strip().split('\n\n')

    for block in subtitle_blocks:
        lines = block.split('\n')
        if len(lines) >= 2:
            try:
                time_match = re.match(r'(.*) --> (.*)', lines[1])
                if time_match:
                    start_time_str, end_time_str = time_match.groups()
                    start_time = parse_time(start_time_str.strip())
                    end_time = parse_time(end_time_str.strip())
                    text = '\n'.join(lines[2:])
                    
                    if start_time is not None and end_time is not None:
                        yield {'start': start_time, 'end': end_time, 'text': text}
            except (ValueError, IndexError) as e:
                print(f"Skipping malformed block in {file_path}: {block}\nError: {e}")

def merge_srt_files(file_paths, output_path, start_timestamps):
    """
    Merges multiple SRT files, starting each at a specified timestamp.
    
    Args:
        file_paths (list): A list of paths to the SRT files to merge.
        output_path (str): The path for the merged output SRT file.
        start_timestamps (list): A list of 'HH:MM:SS' strings for each file's start time.
    """
    merged_subtitles = []
    global_index = 1
    
    for i, file_path in enumerate(file_paths):
        print(f"Processing {os.path.basename(file_path)}...")
        
        # Set the time offset from the provided list for this specific file
        timestamp_str = start_timestamps[i]
        time_offset = parse_simple_time(timestamp_str)
        
        if time_offset is None:
            print(f"Error: Invalid timestamp format '{timestamp_str}' for file {os.path.basename(file_path)}. Skipping file.")
            continue

        subtitles = list(parse_srt_file(file_path))

        if not subtitles:
            print(f"No valid subtitles found in {file_path}, skipping.")
            continue

        for sub in subtitles:
            new_start = sub['start'] + time_offset
            new_end = sub['end'] + time_offset
            
            merged_subtitles.append({
                'index': global_index,
                'start': new_start,
                'end': new_end,
                'text': sub['text']
            })
            global_index += 1

    # Sort all subtitles by their new start time before writing
    merged_subtitles.sort(key=lambda x: x['start'])
    
    # Re-index the sorted subtitles
    for i, sub in enumerate(merged_subtitles):
        sub['index'] = i + 1

    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            for sub in merged_subtitles:
                f.write(f"{sub['index']}\n")
                f.write(f"{format_time(sub['start'])} --> {format_time(sub['end'])}\n")
                f.write(f"{sub['text']}\n\n")
        print(f"\nSuccessfully merged and re-timed {len(file_paths)} files into {output_path}")
    except Exception as e:
        print(f"Error writing to output file {output_path}: {e}")

if __name__ == '__main__':
    # --- Configuration ---
    input_directory = '.'
    output_filename = 'merged_subtitles.srt'
    
    # --- IMPORTANT ---
    # Define the exact start time for EACH subtitle file in HH:MM:SS format.
    # The number of timestamps in this list MUST match the number of .srt files found.
    start_timestamps = [
        '00:00:10', # Start time for the first sorted SRT file
        '00:05:25', # Start time for the second sorted SRT file
        # '00:12:40', # Start time for the third... and so on.
    ]

    # --- Find and Sort SRT Files ---
    def natural_sort_key(s):
        return [int(text) if text.isdigit() else text.lower() for text in re.split('([0-9]+)', s)]

    search_path = os.path.join(input_directory, '*.srt')
    srt_files_to_merge = glob.glob(search_path)
    srt_files_to_merge.sort(key=natural_sort_key)

    # --- Validation and Merge Process ---
    if not srt_files_to_merge:
        print(f"No .srt files found in the directory: {os.path.abspath(input_directory)}")
    elif len(srt_files_to_merge) != len(start_timestamps):
        print("--- CONFIGURATION ERROR ---")
        print("The number of SRT files and the number of start timestamps do not match.")
        print(f"  Found {len(srt_files_to_merge)} SRT files.")
        print(f"  Provided {len(start_timestamps)} timestamps.")
        print("Please ensure the 'start_timestamps' list has one entry for each file.")
    else:
        print(f"Found {len(srt_files_to_merge)} SRT files to merge.")
        print("Merge order and specified start times:")
        for i, f_path in enumerate(srt_files_to_merge):
            print(f"  {i+1}. {os.path.basename(f_path)} -> Starts at {start_timestamps[i]}")
        
        print("-" * 20)
        merge_srt_files(srt_files_to_merge, output_filename, start_timestamps)
