#!/usr/bin/env python3
import ffmpeg
import os
import sys

def check_mp4_integrity(file_path):
    """Check MP4 integrity using ffmpeg-python."""
    try:
        ffmpeg.input(file_path).output('null', f='null').run(capture_stderr=True)
        print(f"{file_path}: No integrity issues found.")
        return True, None
    except ffmpeg.Error as e:
        print(f"{file_path}: Errors found in file integrity:")
        error_message = e.stderr.decode()
        print(error_message)
        return False, error_message

def fix_mp4_file(input_path, output_path):
    """Fix MP4 by re-encoding using ffmpeg-python."""
    # Stream-copy the streams but move the 'moov' atom to the front (+faststart),
    # so the file is progressively/stream-playable — the canonical MP4 fix.
    ffmpeg.input(input_path).output(
        output_path,
        vcodec='copy', acodec='copy',
        movflags='+faststart',
    ).run()
    print(f"File fixed and saved as {output_path}")


def process_file(input_file):
    """Check an MP4 and, if the user agrees, fix it in place (atomically).

    Failing files are written to a temporary fix in the same directory and then
    atomically renamed over the original, so no duplicate 'fixed_*' file is left
    behind and the original is replaced (the file content still differs from the
    broken source). Returns True if the file is now good, False otherwise.
    """
    if not os.path.exists(input_file):
        print(f"File {input_file} does not exist.")
        return False

    integrity_ok, _ = check_mp4_integrity(input_file)
    if integrity_ok:
        print(f"{input_file}: No fix needed.")
        return True

    answer = input(f"Do you want to attempt to fix '{input_file}'? (y/n): ").lower()
    if answer != 'y':
        print("Fix cancelled by user.")
        return False

    directory = os.path.dirname(os.path.abspath(input_file)) or '.'
    # temp must keep a .mp4 suffix so ffmpeg detects the output format
    temp_fix = os.path.join(directory, f".{os.path.basename(input_file)}.fixed.mp4")
    try:
        fix_mp4_file(input_file, temp_fix)
    except ffmpeg.Error as e:
        print(f"{input_file}: Fix failed — {e.stderr.decode(errors='replace')}")
        if os.path.exists(temp_fix):
            os.unlink(temp_fix)
        return False
    try:
        os.replace(temp_fix, input_file)  # atomic overwrite, no duplicate left
    finally:
        if os.path.exists(temp_fix):
            os.unlink(temp_fix)
    print(f"{input_file}: Fixed in place.")
    return True


if __name__ == "__main__":
    if len(sys.argv) > 1:
        files_to_check = sys.argv[1:]
    else:
        files_to_check = [f for f in os.listdir('.') if f.lower().endswith('.mp4')]

    for input_file in files_to_check:
        process_file(input_file)

