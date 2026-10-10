const fs=require('fs'),path=require('path');
let projectRoot=__dirname;while(!fs.existsSync(path.join(projectRoot,'AGENTS.md'))){const parent=path.dirname(projectRoot);if(parent===projectRoot)throw new Error('Project root missing');projectRoot=parent;}
if(!process.argv[2])throw new Error('Pass verified runtime node_modules directory');const sharp=require(path.join(process.argv[2],'sharp'));
const runRoot=path.resolve(__dirname,'..');(async()=>{for(const n of ['side','front','low_aft']){const p=path.join(runRoot,'renders','preview',n+'_comparison');await sharp(p+'.svg').png().toFile(p+'.png');console.log(n,await sharp(p+'.png').metadata());}})();
