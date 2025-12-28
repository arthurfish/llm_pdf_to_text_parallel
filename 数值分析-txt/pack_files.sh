#!/bin/bash

# Define the output file name
OUTPUT_FILE="bundle.txt"

# Clear the output file if it exists, or create a new one
> "$OUTPUT_FILE"

echo "Starting to pack files into $OUTPUT_FILE..."

# Loop through all items in the current directory
for file in *; do
    # Check if it is a regular file and not the script itself or the output file
    if [ -f "$file" ] && [ "$file" != "$OUTPUT_FILE" ] && [ "$file" != "$(basename "$0")" ]; then
        echo "Processing: $file"

        # Append the begin tag with the filename
        echo "<FILE_BEGIN FILE_NAME=$file>" >> "$OUTPUT_FILE"

        # Append the file content
        cat "$file" >> "$OUTPUT_FILE"

        # Ensure a newline exists before the end tag, then append end tag
        echo -e "\n<FILE_END>" >> "$OUTPUT_FILE"
    fi
done

echo "Success. All files have been packed into $OUTPUT_FILE"