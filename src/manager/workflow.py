import os
import shutil
import subprocess
from src.analyzer.runner import FastQCRunner
from src.analyzer.parser import FastQCParser
from src.decision.engine import DecisionEngine
from src.executor.fastp import FastpRunner
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class WorkflowManager:
    def __init__(self, input_path, output_dir, max_iterations=3):
        self.input_path = input_path
        self.output_dir = output_dir
        self.max_iterations = max_iterations
        
        self.qc_runner = FastQCRunner(os.path.join(output_dir, "fastqc_reports"))
        self.decision_engine = DecisionEngine()
        self.fastp_runner = FastpRunner()

    def run(self):
        # 1. Identify Input Files
        files = []
        if os.path.isfile(self.input_path):
            files.append(self.input_path)
        elif os.path.isdir(self.input_path):
            for f in os.listdir(self.input_path):
                if f.endswith(('.fastq', '.fq', '.fastq.gz', '.fq.gz')):
                    files.append(os.path.join(self.input_path, f))
        
        if not files:
            logger.error("No FASTQ files found.")
            return

        for current_file in files:
            self.process_file(current_file)
            
        # Compile MultiQC
        self.run_multiqc()

    def run_multiqc(self):
        logger.info("Generating Final MultiQC Report...")
        cmd = ["multiqc", self.output_dir, "-o", self.output_dir, "--force"]
        try:
            subprocess.run(cmd, check=True)
            logger.info("MultiQC Report Generated Successfully.")
        except (subprocess.CalledProcessError, FileNotFoundError):
            logger.warning("MultiQC failed or not installed. Skipping aggregation.")

    def process_file(self, original_file):
        logger.info(f"Starting processing for: {original_file}")
        
        current_file = original_file
        
        for iteration in range(self.max_iterations + 1):
            logger.info(f"--- Iteration {iteration} ---")
            
            # Step 1: Run FastQC
            qc_data_path = self.qc_runner.run(current_file)
            
            # Step 2: Parse Results
            parser = FastQCParser(qc_data_path)
            issues = parser.check_failure()
            basic_stats = parser.basic_stats
            
            logger.info(f"Issues Found: {len(issues)}")
            for issue in issues:
                logger.info(f"  - {issue['module']}: {issue['status']}")
            
            # AI Check
            explanation = self.decision_engine.get_ai_explanation(issues, basic_stats)
            logger.info(f"AI Analysis: {explanation}")
            
            # Step 3: Check termination condition
            if not issues and iteration > 0:
                logger.info("File passed all QC checks! Finishing.")
                break
            
            if iteration == self.max_iterations:
                logger.warning("Max iterations reached. Stopping.")
                break
            
            # Step 4: Decide Correction
            params, reasoning = self.decision_engine.decide_corrections(issues, iteration, parser)
            if not params:
                logger.info("No corrections recommended by Decision Engine. Stopping.")
                break
                
            logger.info("Applying Corrections:")
            for r in reasoning:
                logger.info(f"  > {r}")
            
            # Step 5: Execute Correction
            # Define output name for this iteration
            basename = os.path.basename(current_file)
            name_part, ext = os.path.splitext(basename)
            if ext == '.gz': 
                name_part, ext2 = os.path.splitext(name_part)
                ext = ext2 + ext
            
            corrected_file = os.path.join(self.output_dir, f"{name_part}_iter{iteration+1}{ext}")
            
            success, err = self.fastp_runner.run(
                current_file, 
                corrected_file, 
                params, 
                json_report=os.path.join(self.output_dir, f"{name_part}_iter{iteration+1}_fastp.json"),
                html_report=os.path.join(self.output_dir, f"{name_part}_iter{iteration+1}_fastp.html")
            )
            
            if success:
                current_file = corrected_file # Update for next loop
            else:
                logger.error("Correction failed. Aborting.")
                break
