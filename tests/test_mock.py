import unittest
from unittest.mock import MagicMock, patch
import os
import shutil
import sys

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Mocking external tools so we don't need them installed
from src.manager.workflow import WorkflowManager
from src.analyzer.parser import FastQCParser
from src.decision.engine import DecisionEngine

class TestFastQHealer(unittest.TestCase):
    
    def setUp(self):
        self.output_dir = "test_output"
        if os.path.exists(self.output_dir):
            shutil.rmtree(self.output_dir)
        os.makedirs(self.output_dir)
        
        # Create a dummy FASTQ file
        self.input_file = os.path.join(self.output_dir, "sample.fastq")
        with open(self.input_file, "w") as f:
            f.write("@SEQ_ID\nGATCGATC\n+\nIIIIIIII")

    def tearDown(self):
        if os.path.exists(self.output_dir):
            shutil.rmtree(self.output_dir)

    @patch('src.analyzer.runner.subprocess.run')
    @patch('src.executor.fastp.subprocess.run')
    @patch('src.analyzer.runner.FastQCRunner.run')
    def test_workflow_logic(self, mock_fastqc, mock_fastp, mock_subproc):
        """
        Simulates:
        Iteration 0: FastQC -> FAIL (Adapter Content) -> Decision: Adapter Trim -> Fastp Runs.
        Iteration 1: FastQC -> PASS -> Finish.
        """
        
        # --- Mock FastQC Runner ---
        # It takes file_path, returns "data_file_path"
        
        # We need to simulate the creation of fastqc_data.txt
        def side_effect_fastqc(file_path):
            basename = os.path.basename(file_path).split('.')[0]
            report_dir = os.path.join(self.output_dir, "fastqc_reports", f"{basename}_fastqc")
            os.makedirs(report_dir, exist_ok=True)
            data_file = os.path.join(report_dir, "fastqc_data.txt")
            
            # If it's the first run (sample.fastq), make it FAIL
            if "sample.fastq" in file_path:
                content = """>>Basic Statistics\tpass
#Measure\tValue
Filename\tsample.fastq
>>END_MODULE
>>Adapter Content\tFAIL
#Name\tValue
Illumina Universal Adapter\t50.0
>>END_MODULE
""" 
            else:
                # Second run (iter1), PASS
                content = """>>Basic Statistics\tpass
#Measure\tValue
Filename\tsample_iter1.fastq
>>END_MODULE
>>Adapter Content\tPASS
>>END_MODULE
"""
            with open(data_file, "w") as f:
                f.write(content)
            return data_file
            
        mock_fastqc.side_effect = side_effect_fastqc
        
        # --- Mock Fastp Runner ---
        # It creates the output file
        def side_effect_fastp(cmd, check=True, stderr=None, text=True):
            # cmd is a list. Input is index 2, Output is index 4 (based on FastpRunner)
            # Actually we mocked subprocess.run inside FastpRunner, but let's mock the Runner class itself might be easier
            # But here we mocked the subprocess inside the module
            pass
            return MagicMock(stderr="fastp done", returncode=0)

        mock_fastp.return_value = MagicMock(stderr="fastp done", returncode=0)
        
        # We need to actually create the output file so the checking loop finds it for next iteration
        # Let's patch FastpRunner.run instead to be safe
        with patch('src.executor.fastp.FastpRunner.run') as mock_runner_run:
            def fastp_run_side_effect(input_f, output_f, params, json_report, html_report):
                with open(output_f, "w") as f:
                    f.write("@SEQ_ID_CORRECTED\nGATC\n+\nIIII")
                return True, "Success"
            
            mock_runner_run.side_effect = fastp_run_side_effect

            # Run Manager
            manager = WorkflowManager(self.input_file, self.output_dir)
            manager.run()
            
            # Assertions
            # 1. FastQC should be called twice (iter0, iter1)
            self.assertEqual(mock_fastqc.call_count, 2)
            
            # 2. Fastp should be called once (to fix iter0)
            self.assertEqual(mock_runner_run.call_count, 1)
            
            # 3. Check logs? (not easy here, but we check execution flow)
            
            # Check if output file exists
            files = os.listdir(self.output_dir)
            print("Output files:", files)
            self.assertTrue(any("iter1" in f for f in files))

if __name__ == '__main__':
    unittest.main()
