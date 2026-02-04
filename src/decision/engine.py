try:
    import ollama
    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False

from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class DecisionEngine:
    def __init__(self, use_ai=True, model="llama3"):
        self.use_ai = use_ai
        self.model = model

    def diagnose(self, parsed_data):
        """
        Diagnose issues based on parsed FastQC data.
        Returns a list of issues and a recommended action plan.
        """
        issues = parsed_data.check_failure()
        return issues

    def decide_corrections(self, issues, current_iteration, parser=None):
        """
        Decides on fastp parameters based on issues.
        """
        params = []
        reasoning = []
        
        # Rule-Based Logic
        # 1. Adapter Content
        adapter_issue = next((i for i in issues if i['module'] == 'Adapter Content'), None)
        if adapter_issue and adapter_issue['status'] in ['FAIL', 'WARN']:
            # fastp enables adapter trimming by default, but we can be explicit or aggressive
            # params.append("--detect_adapter_for_pe") # if PE
            reasoning.append("Adapter contamination detected. Ensuring adapter trimming is enabled.")
        
        # 2. Per base sequence quality (Tail trimming)
        quality_issue = next((i for i in issues if i['module'] == 'Per base sequence quality'), None)
        
        # Smart detection if parser is provided
        drop_index = None
        if parser and (quality_issue and quality_issue['status'] in ['FAIL', 'WARN']):
             drop_index = parser.get_quality_drop_index(threshold=20)
             
        if drop_index:
             # Found a specific drop point
             reasoning.append(f"Quality drop detected at base {drop_index}. Applying tail trimming.")
             params.extend(["--cut_tail", "--cut_right_mean_quality", "20"])
        elif quality_issue and quality_issue['status'] == 'FAIL':
            # Fallback if we couldn't find index but status is fail
            params.extend(["--cut_tail", "--cut_right_mean_quality", "20", "--cut_right_window_size", "4"])
            reasoning.append("Low quality detected (General). Enabling aggressive tail trimming (Q20).")
        elif quality_issue and quality_issue['status'] == 'WARN':
            params.extend(["--cut_tail", "--cut_right_mean_quality", "15"])
            reasoning.append("Slight quality drop detected. Enabling mild tail trimming (Q15).")

        # 3. Overrepresented sequences (PolyG or artifacts)
        # fastp has --trim_poly_g which is great for NovaSeq
        # We can enable it by default or if we see overrepresented sequences
        overrep_issue = next((i for i in issues if i['module'] == 'Overrepresented sequences'), None)
        if overrep_issue:
            params.append("--trim_poly_g")
            reasoning.append("Overrepresented sequences detected. Enabling Poly-G trimming.")
            
        # 4. Length Distribution
        # If we trim too much, we might want to discard short reads
        params.extend(["--length_required", "30"]) # Default safe limit
        
        # Incremental Aggression based on iteration
        if current_iteration > 0:
            reasoning.append(f"Iteration {current_iteration}: Increasing strictness.")
            # Example: Increase quality threshold?
            
        return params, reasoning

    def get_ai_explanation(self, issues, basic_stats):
        """
        Asks Llama 3 for a human-readable explanation of the problems.
        """
        if not self.use_ai or not OLLAMA_AVAILABLE:
            return "AI Analysis Disabled or Ollama library not found."
            
        prompt = f"""
        You are a Bioinformatics Expert. Analyze the following FastQC summary for a FASTQ dataset.
        
        Basic Stats: {basic_stats}
        
        Failed/Warn Modules:
        {issues}
        
        Explain likely causes (e.g., Adapter contamination, PCR duplicates, low-quality library) and recommend general next steps.
        Keep it concise (1 paragraph).
        """
        
        try:
            response = ollama.chat(model=self.model, messages=[
                {'role': 'user', 'content': prompt},
            ])
            return response['message']['content']
        except Exception as e:
            logger.error(f"AI generation failed: {e}")
            return "AI Analysis unavailable."
