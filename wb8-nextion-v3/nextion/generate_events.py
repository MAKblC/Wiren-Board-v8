from pathlib import Path
p=Path(__file__).parent
for page in range(4):
 lines=['// Page Postinitialize:','nAlive.val=4','nOp.val=0','bkcmd=0','// Timer tm0, 1000 ms, event:','if(nAlive.val<5)','{','  nAlive.val+=1','}','if(nAlive.val>=4)','{','  tLink.txt="OFFLINE"','}else','{','  tLink.txt="ONLINE"','}','if(nResult.val==1)','{','  tLink.txt="REJECTED"','}','printh A5 5A '+f'{page:02X}','// nOp is 32 bit; send only low byte using prints','prints nOp.val,1','print nA.val','print nB.val','nSum.val=nA.val+nB.val','nSum.val+=nOp.val',f'nSum.val+={page}','print nSum.val','printh FF FF FF','nOp.val=0']
 # prints number behavior may be uncertain; use explicit opcode branches with printh, robust documented print numeric.
 pos=lines.index('prints nOp.val,1');lines[pos-1:pos+1]=[v for op in [0,1,2,3,4,5,10,11,12,13,14,15] for v in [f'if(nOp.val=={op})','{',f'  printh {op:02X}','}']]
 lines+=['// Touch Release events (each block belongs to named component):']
 if page==0:
  for i in range(12):lines += [f'// bR{i}',f'if(nAlive.val<4&&nOp.val==0&&r{i}.val<2)','{',f'  nA.val={i}',f'  nB.val=1-r{i}.val','  nOp.val=1','}']
 if page==1:
  for name,op,a,b in [('bAuto',2,'0','0'),('bManual',2,'1','0'),('bCheck',2,'2','0'),('bReset',3,'0','0'),('bDay',3,'eDay.val','0'),('bCulture',4,'eCulture.val','eWeek.val'),('bCycle',5,'eStart.val','eEnd.val')]:lines += ['// '+name,'if(nAlive.val<4&&nOp.val==0)','{',f'  nA.val={a}',f'  nB.val={b}',f'  nOp.val={op}','}']
 if page==2:
  for i in range(6):lines += [f'// bL{i}','if(nAlive.val<4&&nOp.val==0)','{','  nA.val=eMin.val','  nB.val=eMax.val',f'  nOp.val={10+i}','}']
 for name,dest in [('bHome',0),('bBack',max(0,page-1)),('bNext',min(3,page+1))]:lines += ['// '+name,'if(nOp.val==0)','{',f'  page p{dest}','}']
 (p/f'p{page}_events.txt').write_text(('\n'.join(lines)+'\n').replace('nAlive',f'nAlive{page}').replace('nResult',f'nResult{page}'))
