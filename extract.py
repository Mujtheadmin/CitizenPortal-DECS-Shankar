import os

# Your specific paths
source_folder = r"C:\Users\Mujtaba\Desktop\desc-citizen-portal"
output_file = r"C:\Users\Mujtaba\Desktop\extracted_text.txt"

def extract_text_with_paths(root_folder, output_path):
    print("Starting text extraction... Please wait.")
    count = 0
    
    with open(output_path, 'w', encoding='utf-8') as outfile:
        for root, dirs, files in os.walk(root_folder):
            for file in files:
                file_path = os.path.join(root, file)
                
                # Format header with file name and full path
                outfile.write(f"\n{'='*80}\n")
                outfile.write(f"FILE NAME: {file}\n")
                outfile.write(f"FILE PATH: {file_path}\n")
                outfile.write(f"{'='*80}\n\n")
                
                # Attempt to read the content
                try:
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as infile:
                        outfile.write(infile.read())
                    count += 1
                except Exception as e:
                    outfile.write(f"[Could not read file contents: {e}]\n")
                
                outfile.write("\n\n")
    
    print(f"Success! Processed {count} files.")
    print(f"Your combined file is saved at: {output_path}")

if __name__ == "__main__":
    extract_text_with_paths(source_folder, output_file)
