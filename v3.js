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
  const dateText = value => { const d = new Date(value); return value && Number.isFinite(d.getTime()) ? d.toISOString().slice(0,10):'Unknown date'; };
  function freshness(section) {
    if (!section?.updated_at) return 'Awaiting first verified refresh.';
    const date = new Date(section.updated_at);
    const stale = (Date.now()-date.getTime())>48*3600*1000;
    return 'Verified '+dateText(section.updated_at)+' UTC'+(stale?' · snapshot may be stale':'')+'.';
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
    $('#activity-status').textContent='Source-linked public snapshot. '+freshness(c);
    $('#activity-dashboard')?.setAttribute('aria-busy','false');
  }
  fetch('/activity/data.json',{cache:'no-cache'}).then(r=>{if(!r.ok)throw Error('Unavailable');return r.json();}).then(render).catch(()=>{
    $('#activity-status').textContent='GitHub snapshot unavailable. Visit the linked GitHub profile.';
    $('#activity-dashboard')?.setAttribute('aria-busy','false');
    $('#activity-calendar')?.replaceChildren();
  });
})();
