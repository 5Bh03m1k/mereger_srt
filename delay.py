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
        # Use 'utf-8-sig' to handle potential BOM (Byte Order Mark)
        with open(file_path, 'r', encoding='utf-8-sig') as f:
            content = f.read()
    except FileNotFoundError:
        print(f"Error: File not found at {file_path}")
        return
    except Exception as e:
        print(f"Error reading file {file_path}: {e}")
        return

    # Split content into individual subtitle blocks
    subtitle_blocks = content.strip().split('\n\n')

    for block in subtitle_blocks:
        lines = block.split('\n')
        if len(lines) >= 2: # A valid block has at least a time line and text
            try:
                # Index is not strictly needed for parsing, so we can be more flexible
                time_match = re.match(r'(.*) --> (.*)', lines[1])
                if time_match:
                    start_time_str, end_time_str = time_match.groups()
                    start_time = parse_time(start_time_str.strip())
                    end_time = parse_time(end_time_str.strip())
                    text = '\n'.join(lines[2:])
                    
                    if start_time is not None and end_time is not None:
                        yield {
                            'start': start_time,
                            'end': end_time,
                            'text': text
                        }
            except (ValueError, IndexError) as e:
                print(f"Skipping malformed block in {file_path}: {block}\nError: {e}")


def merge_srt_files(file_paths, output_path, delay_seconds=0):
    """
    Merges multiple SRT files into a single file, adjusting timestamps.
    
    Args:
        file_paths (list): A list of paths to the SRT files to merge.
        output_path (str): The path for the merged output SRT file.
        delay_seconds (int): The delay in seconds to add between files.
    """
    merged_subtitles = []
    time_offset = timedelta(0)
    global_index = 1
    
    if not isinstance(file_paths, list):
        print("Error: file_paths must be a list of strings.")
        return

    for file_path in file_paths:
        print(f"Processing {os.path.basename(file_path)}...")
        subtitles = list(parse_srt_file(file_path))

        if not subtitles:
            print(f"No valid subtitles found in {file_path}, skipping.")
            continue

        for sub in subtitles:
            # Adjust start and end times with the current offset
            new_start = sub['start'] + time_offset
            new_end = sub['end'] + time_offset
            
            merged_subtitles.append({
                'index': global_index,
                'start': new_start,
                'end': new_end,
                'text': sub['text']
            })
            global_index += 1
        
        # Update the time offset for the next file
        if merged_subtitles:
            last_subtitle_end_time = merged_subtitles[-1]['end']
            # Add the user-defined delay to the offset
            time_offset = last_subtitle_end_time + timedelta(seconds=delay_seconds)

    # Write the merged subtitles to the output file
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            for sub in merged_subtitles:
                f.write(f"{sub['index']}\n")
                f.write(f"{format_time(sub['start'])} --> {format_time(sub['end'])}\n")
                f.write(f"{sub['text']}\n\n")
        print(f"\nSuccessfully merged {len(file_paths)} files into {output_path}")
    except Exception as e:
        print(f"Error writing to output file {output_path}: {e}")


if __name__ == '__main__':
    # --- Configuration ---
    # The directory containing the SRT files you want to merge.
    # Use '.' to represent the current directory where the script is running.
    # You can also use an absolute path, e.g., 'C:/Users/YourUser/Desktop/Subtitles'
    input_directory = '.'

    # The name of the final merged file.
    output_filename = 'merged_subtitles.srt'
    
    # Define the delay in seconds to add after each file is merged.
    # Set to 0 for no delay.
    delay_between_files_seconds = 0.5

    # --- Find and Sort SRT Files ---
    def natural_sort_key(s):
        """A key for sorting strings with numbers in a natural order."""
        return [int(text) if text.isdigit() else text.lower() for text in re.split('([0-9]+)', s)]

    # Create the full search path for .srt files
    search_path = os.path.join(input_directory, '*.srt')
    
    # Find all files matching the pattern
    srt_files_to_merge = glob.glob(search_path)
    
    # Sort the files naturally to ensure correct order (e.g., part1, part2, ..., part10)
    srt_files_to_merge.sort(key=natural_sort_key)

    # --- Run the Merge Process ---
    if not srt_files_to_merge:
        print(f"No .srt files found in the directory: {os.path.abspath(input_directory)}")
    else:
        print(f"Found {len(srt_files_to_merge)} SRT files to merge.")
        print(f"A delay of {delay_between_files_seconds} seconds will be added between each file.")
        print("Merge order:")
        for i, f_path in enumerate(srt_files_to_merge):
            # Print just the filename, not the whole path
            print(f"  {i+1}. {os.path.basename(f_path)}")
        
        print("-" * 20) # Separator
        merge_srt_files(srt_files_to_merge, output_filename, delay_between_files_seconds)
