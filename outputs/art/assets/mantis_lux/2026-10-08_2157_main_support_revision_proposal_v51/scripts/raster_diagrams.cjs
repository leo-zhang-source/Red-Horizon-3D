const fs=require('fs'),path=require('path');
let root=__dirname;while(!fs.existsSync(path.join(root,'AGENTS.md'))){const p=path.dirname(root);if(p===root)throw new Error('No project root');root=p;}
const sharp=require(path.join(process.argv[2],'sharp'));const run=path.resolve(__dirname,'..');
(async()=>{for(const name of ['side_plan','low_aft_plan']){let p=path.join(run,'renders','preview',name);await sharp(p+'.svg').png().toFile(p+'.png');console.log(name,await sharp(p+'.png').metadata());}})();
