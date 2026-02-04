import argparse
import sys
import os

# Ensure src is in path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from manager.workflow import WorkflowManager
from utils.logger import setup_logger

def main():
    parser = argparse.ArgumentParser(description="DeepQC: AI-Driven FASTQ Self-Healing Tool")
    parser.add_argument("--input", "-i", required=True, help="Input FASTQ file or directory")
    parser.add_argument("--output", "-o", required=True, help="Output directory")
    parser.add_argument("--max-iterations", type=int, default=3, help="Maximum correction iterations")
    
    args = parser.parse_args()
    
    logger = setup_logger(log_file=os.path.join(args.output, "pipeline.log"))
    logger.info("Initializing DeepQC...")
    
    if not os.path.exists(args.output):
        os.makedirs(args.output)
        
    manager = WorkflowManager(args.input, args.output, args.max_iterations)
    manager.run()
    
    logger.info("Pipeline Finished.")

if __name__ == "__main__":
    main()
