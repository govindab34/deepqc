import subprocess
import os
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class FastQCRunner:
    def __init__(self, output_dir):
        """
        Initialize FastQCRunner.
        :param output_dir: Directory to store FastQC reports.
        """
        self.output_dir = output_dir
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)

    def run(self, file_path):
        """
        Runs FastQC on a single FASTQ file.
        :param file_path: Path to the input FASTQ file.
        :return: Path to the generated fastqc_data.txt file.
        """
        if not os.path.exists(file_path):
            logger.error(f"Input file not found: {file_path}")
            raise FileNotFoundError(f"File not found: {file_path}")

        logger.info(f"Running FastQC on: {file_path}")
        
        cmd = [
            "fastqc",
            "--outdir", self.output_dir,
            "--extract",  # Extract the zip file automatically
            "--quiet",    # Suppress output
            file_path
        ]

        try:
            subprocess.run(cmd, check=True)
            logger.info("FastQC completed successfully.")
            
            # Construct the expected path to the unzipped data
            # FastQC creates a directory named: <filename_without_ext>_fastqc
            basename = os.path.basename(file_path).split('.')[0]
            # Handle .fastq.gz vs .fastq
            if file_path.endswith(".fastq.gz"):
                 basename = os.path.basename(file_path).replace(".fastq.gz", "")
            elif file_path.endswith(".fq.gz"):
                 basename = os.path.basename(file_path).replace(".fq.gz", "")
            elif file_path.endswith(".fastq"):
                 basename = os.path.basename(file_path).replace(".fastq", "")
            elif file_path.endswith(".fq"):
                 basename = os.path.basename(file_path).replace(".fq", "")

            # Sometimes FastQC naming can be tricky if there are dots in the name.
            # A more robust way is to look for the directory in the output folder.
            # But let's stick to standard behavior first.
            result_dir = os.path.join(self.output_dir, f"{basename}_fastqc")
            data_file = os.path.join(result_dir, "fastqc_data.txt")
            
            if not os.path.exists(data_file):
                logger.warning(f"Expected data file not found at: {data_file}. Trying to find it dynamically.")
                # Fallback: list dirs in output and find the one that matches
                candidates = [d for d in os.listdir(self.output_dir) if os.path.isdir(os.path.join(self.output_dir, d)) and d.startswith(basename)]
                if candidates:
                    data_file = os.path.join(self.output_dir, candidates[0], "fastqc_data.txt")
            
            if not os.path.exists(data_file):
                 logger.error(f"Could not locate fastqc_data.txt for {file_path}")
                 raise FileNotFoundError("FastQC output not found")
                 
            return data_file

        except subprocess.CalledProcessError as e:
            logger.error(f"FastQC execution failed for {file_path}: {e}")
            raise
