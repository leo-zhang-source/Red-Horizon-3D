const fs=require('fs');const path=require('path');
const sharp=require(path.join(process.argv[2],'sharp'));
let root=__dirname;while(!fs.existsSync(path.join(root,'AGENTS.md'))){const next=path.dirname(root);if(next===root)throw Error('Missing project root');root=next;}
const run=path.dirname(__dirname);const src=path.join(run,'renders/preview/l0_vs_proposed_v2_section_r2.svg');const out=path.join(run,'renders/preview/l0_vs_proposed_v2_section_r2_full.png');
(async()=>{const result=await sharp(src).png().toFile(out);if(result.width!==1440||result.height!==1030)throw Error('Canvas dimensions mismatch');fs.writeFileSync(path.join(run,'data/figure_render.json'),JSON.stringify({renderer:'bundled sharp/librsvg',input:path.relative(root,src),output:path.relative(root,out),result},null,2));console.log(result);})();
