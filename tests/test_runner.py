import os
import subprocess
import unittest

class RunnerTests(unittest.TestCase):
    def test_selected_models(self):
        env = {k:v for k,v in os.environ.items() if k not in {"RUN_DIR","QWEN_SIZE"}}
        for script, model, config, output in (
            ("run.sh","Qwen/Qwen3-1.7B","configs/qwen3_1.7b.json","runs/q17"),
            ("run06.sh","Qwen/Qwen3-0.6B","configs/qwen3_0.6b.json","runs/q06"),
        ):
            subprocess.run(["bash","-n",script],check=True)
            actual=subprocess.check_output(["bash",script,"config"],text=True,env=env)
            self.assertEqual(actual.split(),[model,config,output])
