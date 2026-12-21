"""第8版の同梱データから全CSVおよび二つのHTMLを再生成。Python 3.10以上。"""
from pathlib import Path
import sys,subprocess
P=Path(__file__).resolve().parent
STEPS='run verify additional compare_labor time_losses periods monday policy entrances integrate check_ic compare grid_view'.split()
def main():
    for i,name in enumerate(STEPS,1):
        print(f'[{i}/{len(STEPS)}] {name}.py',flush=True)
        subprocess.run([sys.executable,str(P/(name+'.py'))],cwd=P,check=True)
    print('第8版の再計算と照合を完了しました。')
if __name__=='__main__':main()
