import subprocess
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class FastpRunner:
    def __init__(self):
        pass

    def run(self, input_file, output_file, params=None, json_report=None, html_report=None):
        """
        Runs fastp with given parameters.
        :param input_file: Path to input FASTQ
        :param output_file: Path to output FASTQ
        :param params: List of additional arguments (e.g. ['--cut_tail', '--cut_mean_quality', '20'])
        """
        cmd = [
            "fastp",
            "-i", input_file,
            "-o", output_file,
        ]

        if json_report:
            cmd.extend(["-j", json_report])
        else:
            cmd.extend(["-j", "/dev/null" if not subprocess.os.name == 'nt' else "NUL"])
            
        if html_report:
            cmd.extend(["-h", html_report])
        else:
            cmd.extend(["-h", "/dev/null" if not subprocess.os.name == 'nt' else "NUL"])

        if params:
            cmd.extend(params)

        logger.info(f"Running fastp: {' '.join(cmd)}")
        
        try:
            # Capture output if needed, but fastp prints stats to stderr
            result = subprocess.run(cmd, check=True, stderr=subprocess.PIPE, text=True)
            logger.info("Fastp completed successfully.")
            return True, result.stderr
        except subprocess.CalledProcessError as e:
            logger.error(f"Fastp failed: {e.stderr}")
            return False, e.stderr
