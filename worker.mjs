import html from './index.html';

const bytes = value => Uint8Array.from(atob(value), c => c.charCodeAt(0));

async function publish(req, env) {
  const signature = req.headers.get('X-Signature') || '';
  if (!/^[A-Za-z0-9+/]{86}==$/.test(signature)) return new Response(null,{status:401});
  if (!(Number(req.headers.get('Content-Length')) <= 1804096)) return new Response(null,{status:413});
  const data = new Uint8Array(await req.arrayBuffer());
  const key = await crypto.subtle.importKey('raw',bytes(env.PUBLIC_KEY),'Ed25519',false,['verify']);
  if (!await crypto.subtle.verify('Ed25519',key,bytes(signature),data)) return new Response(null,{status:401});
  const split = data.indexOf(10);
  if (split < 1 || split > 4096) return new Response(null,{status:400});
  const {id,time,caption,action='publish',size='medium'} = JSON.parse(new TextDecoder().decode(data.slice(0,split)));
  const photo = data.slice(split+1);
  if (!/^[a-f0-9]{64}$/.test(id) || !Number.isSafeInteger(time) ||
      Math.abs(Date.now()-time)>300000 || typeof caption !== 'string')
    return new Response(null,{status:400});
  const sizes = ['small','medium','big'];
  if (action !== 'publish') {
    if (photo.length) return new Response(null,{status:400});
    if (action === 'delete')
      await env.DB.prepare('DELETE FROM art WHERE id=?').bind(id).run();
    else if (sizes.includes(action))
      await env.DB.prepare('UPDATE art SET size=? WHERE id=?').bind(action,id).run();
    else return new Response(null,{status:400});
    return new Response(null,{status:204});
  }
  if (!sizes.includes(size) ||
      new TextDecoder().decode(photo.slice(8,12)) !== 'WEBP' || photo.length>1800000)
    return new Response(null,{status:400});
  await env.DB.prepare('INSERT OR IGNORE INTO art (id,created,caption,photo,size) VALUES (?,?,?,?,?)')
    .bind(id,time,caption,photo.buffer,size).run();
  return new Response(null,{status:204});
}

export default {
  async fetch(req,env) {
    const path = new URL(req.url).pathname;
    if (path==='/publish' && req.method==='POST') return publish(req,env);
    if (!['GET','HEAD'].includes(req.method)) return new Response(null,{status:405});
    if (path==='/') return new Response(html,{headers:{
      'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store',
      'Content-Security-Policy':"default-src 'self'; img-src 'self' data:; script-src 'unsafe-inline' https://cdnjs.cloudflare.com; style-src 'unsafe-inline'; frame-ancestors 'none'"
    }});
    if (path==='/art') {
      const {results} = await env.DB.prepare('SELECT id,size FROM art ORDER BY created DESC,id DESC LIMIT 52').all();
      return Response.json(results.map(row=>"/art/"+row.id+"?size="+row.size),{headers:{'Cache-Control':'no-store'}});
    }
    if (/^\/art\/[a-f0-9]{64}$/.test(path)) {
      const photo = await env.DB.prepare('SELECT photo FROM art WHERE id=?').bind(path.slice(5)).first('photo');
      if (photo) return new Response(new Uint8Array(photo),{headers:{
        'Content-Type':'image/webp','Cache-Control':'no-store','X-Content-Type-Options':'nosniff'
      }});
    }
    return new Response(null,{status:404});
  }
};
