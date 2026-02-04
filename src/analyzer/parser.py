import os
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class FastQCParser:
    def __init__(self, data_file):
        """
        Parses fastqc_data.txt
        :param data_file: Path to fastqc_data.txt
        """
        self.data_file = data_file
        self.modules = {}
        self.basic_stats = {}
        self.module_statuses = {}
        self._parse()

    def get_quality_drop_index(self, threshold=20):
        """
        Analyzes 'Per base sequence quality' to find the first base where the lower quartile drops below threshold.
        Returns the base index (1-based) or None if no drop is found.
        """
        data = self.get_module_data('Per base sequence quality')
        if not data:
            return None
            
        # Skip header if it starts with #
        start_idx = 0
        if data and data[0].startswith('#'):
            start_idx = 1
            
        for line in data[start_idx:]:
             parts = line.split('\t')
             if len(parts) < 4: continue
             
             base_range = parts[0]
             # Format can be "1" or "10-14"
             lower_quartile = float(parts[3])
             
             if lower_quartile < threshold:
                 # Return the start of the range
                 return int(base_range.split('-')[0])
        return None


    def _parse(self):
        if not os.path.exists(self.data_file):
            logger.error(f"FastQC data file not found: {self.data_file}")
            return

        with open(self.data_file, 'r') as f:
            lines = f.readlines()

        # Parse Basic Statistics first
        # It's usually the first module
        current_module = None
        module_content = []

        for line in lines:
            line = line.strip()
            if not line:
                continue

            if line.startswith(">>"):
                if line == ">>END_MODULE":
                    if current_module:
                        self.modules[current_module] = module_content
                        current_module = None
                        module_content = []
                else:
                    # New Module
                    parts = line[2:].split('\t')
                    module_name = parts[0]
                    status = parts[1] if len(parts) > 1 else 'unknown'
                    
                    current_module = module_name
                    self.module_statuses[module_name] = status
            else:
                if current_module:
                    module_content.append(line)

        # Process Basic Statistics specifically
        if 'Basic Statistics' in self.modules:
            for line in self.modules['Basic Statistics']:
                if line.startswith('#'): continue
                parts = line.split('\t')
                if len(parts) >= 2:
                    self.basic_stats[parts[0]] = parts[1]

    def get_status(self, module_name):
        return self.module_statuses.get(module_name, 'Unknown')

    def get_module_data(self, module_name):
        return self.modules.get(module_name, [])

    def get_basic_stat(self, key):
        return self.basic_stats.get(key, None)

    def check_failure(self, module_list=None):
        """
        Returns a list of modules that Failed or Warned.
        """
        issues = []
        target_modules = module_list if module_list else self.module_statuses.keys()
        
        for mod in target_modules:
            status = self.get_status(mod)
            if status == 'FAIL':
                issues.append({'module': mod, 'status': 'FAIL'})
            elif status == 'WARN':
                issues.append({'module': mod, 'status': 'WARN'})
        return issues
