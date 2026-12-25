(() => {
  'use strict';
  const $ = (s, root = document) => root.querySelector(s);
  const el = (tag, text, cls) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  };
  document.querySelectorAll('[data-filter]').forEach(select => {
    const key = select.dataset.filter;
    const list = document.querySelector('[data-filter-list="'+key+'"]');
    const status = document.querySelector('[data-filter-count="'+key+'"]');
    if (!list) return;
    function update() {
      let visible = 0;
      list.querySelectorAll('[data-tech]').forEach(card => {
        card.hidden = select.value !== 'all' && !card.dataset.tech.split('|').includes(select.value);
        if (!card.hidden) visible++;
      });
      if (status) status.textContent = visible+' project'+(visible===1?'':'s');
      document.dispatchEvent(new Event('portfolio:filterchange'));
    }
    select.addEventListener('change', update);
    update();
  });
  const entries = [
    ['Home','/'],['Featured projects','/#projects'],['Modulr case study','/projects/modulr/'],
    ['Local Brain MCP case study','/projects/local-brain-mcp/'],['FocusFlow case study','/projects/focusflow/'],
    ["It's My Reading Room case study",'/projects/itsmy-reading-room/'],['Engineering Lab','/lab/'],
    ['GitHub activity','/#developer-activity'],['Achievements','/#achievements'],['Journey','/#journey'],
    ['Articles','/articles/'],['Analytics','/analytics/'],['Contact','/#contact']
  ];
  const dialog = el('dialog',undefined,'v3-command');
  dialog.setAttribute('aria-labelledby','v3-command-title');
  const top = el('div',undefined,'v3-command-top'), heading = el('h2','Quick navigation');
  heading.id = 'v3-command-title';
  const close = el('button','Close'); close.type='button'; close.addEventListener('click',()=>dialog.close());
  top.append(heading,close);
  const search = el('input'); search.type='search'; search.placeholder='Search pages and projects'; search.setAttribute('aria-label','Search pages and projects');
  const list = el('div',undefined,'v3-command-list');
  dialog.append(top,search,list); document.body.append(dialog);
  function refresh() {
    list.replaceChildren();
    entries.filter(([name])=>name.toLowerCase().includes(search.value.trim().toLowerCase())).forEach(([name,url])=>{
      const a = el('a',name); a.href=url; a.addEventListener('click',()=>dialog.close()); list.append(a);
    });
    if (!list.children.length) list.append(el('p','No matching destination.','v3-muted'));
  }
  function open() { if (!dialog.open) { search.value='';refresh();dialog.showModal();search.focus(); } }
  search.addEventListener('input',refresh);
  search.addEventListener('keydown',e=>{if(e.key==='Enter'){const first=$('a',list);if(first){e.preventDefault();first.click();}}if(e.key==='ArrowDown'){$('a',list)?.focus();e.preventDefault();}});
  document.querySelectorAll('[data-command-open]').forEach(button=>button.addEventListener('click',open));
  document.addEventListener('keydown',event=>{if((event.ctrlKey||event.metaKey)&&event.key.toLowerCase()==='k'){event.preventDefault();open();}});
  if (!$('#activity-calendar')) return;
  const validURL = url => { try { const u=new URL(url);return u.protocol==='https:'&&u.hostname==='github.com'?u.href:null;}catch{return null;} };
  const dateText = value => { const d = new Date(value); return value && Number.isFinite(d.getTime()) ? d.toISOString().slice(0,10):'Unknown date'; };
  function freshness(section) {
    if (!section?.updated_at) return 'Awaiting first verified refresh.';
    const date = new Date(section.updated_at);
    const stale = (Date.now()-date.getTime())>48*3600*1000;
    return 'Verified '+dateText(section.updated_at)+' UTC'+(stale?' · snapshot may be stale':'')+'.';
  }
  function panel(id, title, description, section) {
    const p = $(id);p.replaceChildren(el('h3',title),el('p',description,'v3-muted'),el('small',freshness(section)));
    return p;
  }
  function items(id,title,description,section) {
    const p=panel(id,title,description,section);
    if (!section?.items?.length) { p.append(el('p',section?.updated_at?'No matching public records.':'Data not yet available.','v3-muted'));return; }
    const ul=el('ul',undefined,'v3-activity-list');
    section.items.slice(0,8).forEach(item=>{
      const url=validURL(item.url); if(!url)return;
      const li=el('li'),a=el('a',item.title);a.href=url;a.target='_blank';a.rel='noopener noreferrer';
      li.append(a,el('small',item.repo+' · '+dateText(item.date)));ul.append(li);
    });
    p.append(ul);
  }
  function render(data) {
    if(data.schema!==1)throw Error('Unknown data schema');
    const c=data.calendar,days=c?.days;
    if(!Array.isArray(days)||!days.length||days.some(d=>!Number.isInteger(d.count)||d.count<0||!/^\d{4}-\d{2}-\d{2}$/.test(d.date)))throw Error('Invalid calendar');
    const outer=$('#activity-calendar');outer.classList.add('v3-panel');outer.replaceChildren();
    const head=el('div',undefined,'v3-cal-head');
    head.append(el('h3','Public contributions'),el('strong',days.reduce((sum,d)=>sum+d.count,0).toLocaleString('en-US')));
    outer.append(head,el('p',days[0].date+' – '+days.at(-1).date+' · GitHub public calendar','v3-muted'));
    const scroll=el('div',undefined,'v3-calendar-scroll'),grid=el('div',undefined,'v3-calendar');
    scroll.tabIndex=0; scroll.setAttribute('role','region');scroll.setAttribute('aria-label','Contribution heatmap; scroll horizontally to view dates');
    grid.setAttribute('role','img');grid.setAttribute('aria-label','Public contributions by date');
    for(let i=0;i<new Date(days[0].date+'T00:00:00Z').getUTCDay();i++)grid.append(el('span',undefined,'v3-day blank'));
    days.forEach(d=>{const level=d.count===0?0:d.count<=2?1:d.count<=5?2:d.count<=10?3:4;const cell=el('span',undefined,'v3-day level'+level);cell.title=d.date+': '+d.count+' contributions';grid.append(cell);});
    scroll.append(grid);outer.append(scroll);
    const legend=el('div',undefined,'v3-calendar-legend');legend.append(el('span','0'));
    for(let i=0;i<5;i++)legend.append(el('span',undefined,'v3-day level'+i));legend.append(el('span','11+'));
    outer.append(legend,el('small',freshness(c)));
    const source=el('a','Official GitHub calendar ↗','v3-link');source.href='https://github.com/cosmiccoder200x-sys';source.target='_blank';source.rel='noopener noreferrer';outer.append(source);
    items('#activity-commits','Recent repository commits','Latest commits in selected public projects; not a personal commit count.',data.commits);
    items('#activity-prs','Merged open-source PRs','Verified contributions to external public repositories.',data.pulls);
    items('#activity-releases','Latest published releases','Published releases in selected public projects.',data.releases);
    const p=panel('#activity-languages','Repository languages','Detected source-code bytes across selected public projects; not a measure of proficiency.',data.languages);
    const languages=(data.languages?.items||[]).filter(item=>Number.isFinite(item.bytes)&&item.bytes>0);
    const total=languages.reduce((sum,item)=>sum+item.bytes,0);
    if(total){languages.slice(0,8).forEach(item=>{const percent=100*item.bytes/total,row=el('div',undefined,'v3-language-row'),bar=el('div',undefined,'v3-language-bar'),fill=el('span');fill.style.width=percent+'%';bar.append(fill);row.append(el('span',item.name),el('span',percent.toFixed(1)+'%'),bar);p.append(row);});}
    else p.append(el('p',data.languages?.updated_at?'No detected languages.':'Language data not yet available.','v3-muted'));
    $('#activity-status').textContent='Source-linked public snapshot. '+freshness(c)+' Each dataset has its own refresh date.';
    $('#activity-dashboard')?.setAttribute('aria-busy','false');
  }
  fetch('/activity/data.json',{cache:'no-cache'}).then(r=>{if(!r.ok)throw Error('Unavailable');return r.json();}).then(render).catch(()=>{
    $('#activity-status').textContent='GitHub snapshot unavailable. Visit the linked GitHub profile.';
    $('#activity-dashboard')?.setAttribute('aria-busy','false');
    ['#activity-calendar','#activity-commits','#activity-prs','#activity-languages','#activity-releases'].forEach(id=>$(id)?.replaceChildren());
  });
})();
