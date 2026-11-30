"""Einward native Windows client. No browser or HTTP UI server."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading, queue, json, shutil, time
from pathlib import Path
import einward as core
import model_manager as manager
import memory_planner as planner
import arithmetic_verifier as arithmetic
import bounded_tools as tools
from llama_backend import LocalBackend
import docker_verifier as sandbox
import gguf_directory as directory
from team_memory import Memory
import role_router as router
import team_workflow as workflows
import update_check as updates
import output_contract as contracts
from activation import Activation
import offline_license as licenses

BG='#0B1020'; PANEL='#141D31'; EDGE='#293956'; TEXT='#F1F5F9'; MUTED='#ACBAD2'; BLUE='#78B7FF'; VIOLET='#B8A6FF'; TEAL='#2DD4BF'
DESCRIPTIONS={'developer':'Código e software','research':'Ciência e evidências','business':'Estratégia e negócios','creator':'Conteúdo e criatividade','auditor':'Qualidade e revisão','data':'Dados e automação','universal':'Missões gerais'}
TEAM_COLORS={'developer':'#78B7FF','research':'#B8A6FF','business':'#F5C97A','creator':'#F0A6D6','auditor':'#86D7B4','data':'#76DCE9','universal':'#CBD5E1'}
class App:
    def __init__(self,root):
        self.root=root; self.q=queue.Queue(); self.team='developer'; self.job=None; self.selected=None; self.models=[]; self.files=[]; self.running=False; self.refreshing=False; self.pulling=False; self.pull_cancel=False; self.arithmetic_spec=None; self.sandbox_spec=None; self.memory_ids=[]; self.role_models={}; self.output_contract=None; self.tool_plan=[]; self.planning=False; self.backend_config=None; self.mission_thread=None; self.buttons={}; self.history=[]; self.update_busy=False; self.activation=Activation(core.ROOT); self.onboarding=core.ROOT/'onboarding-v1.json'
        root.title('Einward | Local Intelligence'); root.geometry('1180x850'); root.minsize(800,600); root.configure(bg=BG)
        root.option_add('*Font',('Segoe UI',10))
        style=ttk.Style(root); style.theme_use('clam')
        style.configure('TCombobox',fieldbackground=PANEL,background=EDGE,foreground=TEXT,arrowcolor=BLUE,padding=7)
        style.map('TCombobox',fieldbackground=[('readonly',PANEL)],foreground=[('readonly',TEXT)],selectbackground=[('readonly',PANEL)],selectforeground=[('readonly',TEXT)])
        style.configure('Horizontal.TProgressbar',background=BLUE,troughcolor=EDGE,bordercolor=EDGE,lightcolor=BLUE,darkcolor=BLUE)
        root.option_add('*TCombobox*Listbox.background',PANEL);root.option_add('*TCombobox*Listbox.foreground',TEXT)
        top=tk.Frame(root,bg=BG,padx=26,pady=17);top.pack(fill='x')
        tk.Label(top,text='◈  E I N W A R D',fg=TEXT,bg=BG,font=('Segoe UI Semibold',21)).pack(side='left')
        self.health=tk.Label(top,text='Connecting…',fg=TEAL,bg=BG);self.health.pack(side='right')
        self.btn(top,'Ajuda / início',self.welcome).pack(side='right',padx=7)
        self.btn(top,'Produtos / licenças',self.license_window).pack(side='right',padx=7)
        self.btn(top,'Versão '+core.VERSION,self.check_update).pack(side='right')
        tk.Frame(root,bg=EDGE,height=1).pack(fill='x')
        area=tk.Frame(root,bg=BG,padx=24,pady=20);area.pack(fill='both',expand=True);area.columnconfigure(0,weight=5);area.columnconfigure(1,weight=4);area.rowconfigure(0,weight=1)
        left=tk.Frame(area,bg=BG);left.grid(row=0,column=0,sticky='nsew',padx=(0,12));right=tk.Frame(area,bg=BG);right.grid(row=0,column=1,sticky='nsew')
        self.label(left,'LOCAL INTELLIGENCE  /  NATIVE DESKTOP',VIOLET,10).pack(anchor='w')
        self.label(left,'Sua equipe.\nSeu computador.',TEXT,28).pack(anchor='w',pady=(3,12))
        teams=self.panel(left,'01  /  Escolha sua equipe')
        grid=tk.Frame(teams,bg=PANEL);grid.pack(fill='x');[grid.columnconfigure(i,weight=1,uniform='team') for i in range(3)]
        for i,(key,t) in enumerate(core.TEAMS.items()):
            b=tk.Button(grid,text=t[0]+'\n'+DESCRIPTIONS[key],command=lambda k=key:self.choose(k),bg=BG,fg=TEXT,activebackground=EDGE,activeforeground=TEXT,relief='flat',justify='left',anchor='w',padx=11,pady=9,wraplength=150,highlightthickness=1,highlightbackground=EDGE)
            b.configure(fg=TEAM_COLORS[key]);b.grid(row=i//3,column=i%3,sticky='nsew',padx=3,pady=3);self.buttons[key]=b
        task=self.panel(left,'02  /  Defina sua missão',expand=True)
        self.goal=tk.Text(task,height=5,bg=BG,fg=TEXT,insertbackground=TEXT,relief='flat',wrap='word',padx=10,pady=9,highlightthickness=1,highlightbackground=EDGE,undo=True);self.goal.pack(fill='both',expand=True)
        self.label(task,'Critérios literais (separe por ;, opcional)',MUTED,9,PANEL).pack(anchor='w',pady=(5,0));self.criteria=tk.Entry(task,bg=BG,fg=TEXT,insertbackground=TEXT,relief='flat');self.criteria.pack(fill='x',ipady=5)
        fields=tk.Frame(task,bg=PANEL);fields.pack(fill='x',pady=(10,0));fields.columnconfigure(0,weight=3);fields.columnconfigure(1,weight=2)
        self.label(fields,'Modelo local',MUTED,10,PANEL).grid(row=0,column=0,sticky='w');self.label(fields,'Perfil',MUTED,10,PANEL).grid(row=0,column=1,sticky='w',padx=(8,0))
        self.model=ttk.Combobox(fields,state='readonly');self.model.grid(row=1,column=0,sticky='ew')
        self.mode=ttk.Combobox(fields,state='readonly',values=['eco','balanced','deep']);self.mode.set('eco');self.mode.grid(row=1,column=1,sticky='ew',padx=(8,0))
        frow=tk.Frame(task,bg=PANEL);frow.pack(fill='x',pady=(8,0));self.btn(frow,'+ Arquivos de contexto',self.add_files).pack(side='left');self.btn(frow,'Limpar',self.clear_files).pack(side='left',padx=5);self.btn(frow,'Testes de código',self.set_tests).pack(side='left',padx=5)
        toolrow=tk.Frame(task,bg=PANEL);toolrow.pack(fill='x',pady=(4,0))
        self.btn(toolrow,'Ferramentas autorizadas',self.set_tools).pack(side='left')
        self.btn(toolrow,'Sandbox Python',self.set_sandbox).pack(side='left',padx=5)
        self.btn(toolrow,'Memória',self.manage_memory).pack(side='left',padx=5)
        self.btn(toolrow,'Modelos por agente',self.set_role_models).pack(side='left',padx=5)
        workflowrow=tk.Frame(task,bg=PANEL);workflowrow.pack(fill='x',pady=(4,0))
        self.btn(workflowrow,'Orquestrar várias equipes',self.configure_workflow).pack(side='left')
        self.btn(workflowrow,'Contrato de saída',self.set_contract).pack(side='left',padx=5)
        self.filelabel=self.label(task,'Nenhum arquivo selecionado',MUTED,9,PANEL);self.filelabel.pack(anchor='w',pady=(5,0))
        self.runbtn=self.btn(task,'INICIAR MISSÃO  →',self.start,BLUE,'#101728');self.runbtn.pack(fill='x',pady=(10,0));self.runbtn.configure(state='disabled')
        hw=self.panel(right,'Motor local')
        self.hw=self.label(hw,'Detectando hardware…',TEXT,12,PANEL);self.hw.pack(anchor='w')
        tools=tk.Frame(hw,bg=PANEL);tools.pack(fill='x',pady=(8,0))
        self.btn(tools,'Atualizar modelos',self.refresh).pack(side='left')
        self.btn(tools,'Gerenciar modelos',self.manage_models).pack(side='left',padx=5)
        self.btn(tools,'GGUF',self.inspect_model).pack(side='left')
        self.btn(hw,'Configurar motor GGUF experimental',self.configure_backend).pack(anchor='w',pady=(5,0))
        self.backend_label=self.label(hw,'Motor: Ollama',MUTED,9,PANEL);self.backend_label.pack(anchor='w')
        flow=self.panel(right,'03  /  Atividade da equipe',expand=True)
        self.roles=self.label(flow,'',MUTED,10,PANEL);self.roles.pack(anchor='w')
        self.progress=ttk.Progressbar(flow,maximum=4,mode='determinate');self.progress.pack(fill='x',pady=9)
        self.status=self.label(flow,'Aguardando missão.',TEAL,10,PANEL);self.status.pack(anchor='w')
        outframe=tk.Frame(flow,bg=PANEL);outframe.pack(fill='both',expand=True,pady=(8,0))
        self.output=tk.Text(outframe,bg=BG,fg=TEXT,wrap='word',relief='flat',padx=10,pady=10,height=9,state='disabled');self.output.pack(side='left',fill='both',expand=True)
        scroll=ttk.Scrollbar(outframe,command=self.output.yview);scroll.pack(side='right',fill='y');self.output.configure(yscrollcommand=scroll.set)
        actions=tk.Frame(flow,bg=PANEL);actions.pack(fill='x',pady=(6,0))
        self.btn(actions,'Histórico',self.open_history).pack(side='left');self.btn(actions,'Exportar',self.open_deliveries).pack(side='left',padx=5);self.btn(actions,'Privacidade',self.protect_old_data).pack(side='left',padx=5);self.cancelbtn=self.btn(actions,'Cancelar',self.cancel);self.cancelbtn.pack(side='right');self.cancelbtn.configure(state='disabled')
        self.choose('developer');self.refresh();root.after(250,self.tick);root.protocol('WM_DELETE_WINDOW',self.close)
        if not self.onboarding.exists():root.after(900,self.welcome)
    def license_window(self):
        if self.running or self.planning or self.pulling:return
        win=tk.Toplevel(self.root);win.title('Einward | Produtos e licenças');win.geometry('700x550');win.configure(bg=BG)
        self.label(win,'Sua equipe, sua escolha.',TEXT,22).pack(anchor='w',padx=20,pady=(18,5))
        status=self.label(win,'',TEAL,11);status.pack(anchor='w',padx=20,pady=5)
        grid=tk.Frame(win,bg=BG);grid.pack(fill='x',padx=16,pady=9)
        for i in range(2):grid.columnconfigure(i,weight=1)
        labels={}
        for i,(key,t) in enumerate(core.TEAMS.items()):
            tile=tk.Frame(grid,bg=PANEL,highlightbackground=EDGE,highlightthickness=1,padx=12,pady=9);tile.grid(row=i//2,column=i%2,sticky='nsew',padx=4,pady=4)
            self.label(tile,t[0],TEAM_COLORS[key],13,PANEL).pack(anchor='w')
            self.label(tile,DESCRIPTIONS[key],MUTED,10,PANEL).pack(anchor='w')
            labels[key]=self.label(tile,'',TEXT,9,PANEL);labels[key].pack(anchor='w')
        def refresh():
            info=self.activation.status();status.configure(text='Canal beta: todas as equipes liberadas' if info['mode']=='beta' else 'Licença: '+info['mode']+' | Validade: '+str(info.get('expires') or 'sem prazo'))
            for k,l in labels.items():l.configure(text='Disponível' if k in info['teams'] else 'Não ativada')
        def activate():
            if self.running:return
            path=filedialog.askopenfilename(parent=win,title='Selecionar licença',filetypes=[('Licença JSON','*.json'),('Todos','*.*')])
            if not path:return
            try:self.activation.activate(path);refresh()
            except Exception as ex:messagebox.showwarning('Licença',str(ex),parent=win)
        def deactivate():
            if not self.running and messagebox.askyesno('Licença','Remover a licença local? Guarde o arquivo original.',parent=win):self.activation.deactivate();refresh()
        def test():
            try:info=licenses.self_test();messagebox.showinfo('Teste local','Assinatura válida, alteração rejeitada, equipe não autorizada bloqueada. Chaves de teste descartadas.',parent=win)
            except Exception as ex:messagebox.showwarning('Teste local',str(ex),parent=win)
        bar=tk.Frame(win,bg=BG);bar.pack(fill='x',padx=20,pady=9)
        enabled='disabled' if self.activation.key is None else 'normal'
        self.btn(bar,'Importar licença',activate,BLUE,BG).pack(side='left')
        for widget in bar.winfo_children():widget.configure(state=enabled)
        b=self.btn(bar,'Remover licença',deactivate);b.pack(side='left',padx=5);b.configure(state=enabled)
        self.btn(bar,'Testar assinatura offline',test).pack(side='right')
        refresh()
    def welcome(self):
        if self.running or self.planning or self.pulling:return
        if getattr(self,'welcome_window',None) and self.welcome_window.winfo_exists():self.welcome_window.lift();return
        win=tk.Toplevel(self.root);self.welcome_window=win;win.title('Bem-vindo ao Einward');win.geometry('680x470');win.configure(bg=BG)
        self.label(win,'Sua equipe. Seu computador.',TEXT,23).pack(anchor='w',padx=20,pady=(18,6))
        self.label(win,'Comece em três passos · beta local',VIOLET,11).pack(anchor='w',padx=20)
        m=core.hardware();self.label(win,f"RAM: {m['total_gib']} GiB | Livre: {m['free_gib']} GiB | Perfil: {m['profile']}",TEAL,11).pack(anchor='w',padx=20,pady=12)
        for line in ['1. Instale e inicie o Ollama oficial.','2. Escolha um modelo local que caiba na memória.','3. Selecione a equipe e descreva a missão.']:
            self.label(win,line,TEXT,12).pack(anchor='w',padx=20,pady=5)
        self.label(win,'Inferência local; downloads e consulta de versões usam internet.\nNovos dados privados protegidos por DPAPI no app Windows.\nMigre dados antigos no botão Privacidade; exportações são abertas.\nResultados da IA exigem revisão humana. O 35B não está validado.',MUTED,10).pack(anchor='w',padx=20,pady=14)
        bar=tk.Frame(win,bg=BG);bar.pack(fill='x',padx=20,pady=10)
        def finish(example=False):
            core.atomic(self.onboarding,{'seen':True,'version':core.VERSION})
            if example:
                self.choose('universal');self.goal.delete('1.0','end');self.goal.insert('1.0','Crie uma lista de três passos para organizar uma mesa de estudos.');self.mode.set('eco')
            win.destroy()
        self.btn(bar,'Ollama oficial',lambda:__import__('webbrowser').open('https://ollama.com/download/windows')).pack(side='left')
        self.btn(bar,'Gerenciar modelos',lambda:(finish(),self.manage_models())).pack(side='left',padx=5)
        self.btn(bar,'Missão de exemplo',lambda:finish(True),BLUE,BG).pack(side='right')
        self.btn(win,'Já conheço o Einward',finish).pack(anchor='e',padx=20)
    def check_update(self):
        if self.update_busy:return
        if not messagebox.askyesno('Atualizações','Consultar a página pública de versões no GitHub? Nenhuma missão ou arquivo será enviado. Nenhum instalador será executado automaticamente.'):return
        self.update_busy=True
        def worker():
            try:self.q.put(('update_result',(updates.check(core.VERSION),None)))
            except Exception as ex:self.q.put(('update_result',(None,type(ex).__name__)))
        threading.Thread(target=worker,daemon=True).start()
    def label(self,parent,text,color,size,bg=BG):
        return tk.Label(parent,text=text,fg=color,bg=bg,font=('Segoe UI',size),justify='left',anchor='w')
    def panel(self,parent,title,expand=False):
        p=tk.Frame(parent,bg=PANEL,padx=13,pady=11,highlightthickness=1,highlightbackground=EDGE);p.pack(fill='both' if expand else 'x',expand=expand,pady=(0,9));self.label(p,title,TEXT,12,PANEL).pack(anchor='w',pady=(0,7));return p
    def btn(self,p,text,action,bg=EDGE,fg=TEXT):
        return tk.Button(p,text=text,command=action,bg=bg,fg=fg,activebackground=VIOLET,activeforeground=BG,disabledforeground=MUTED,relief='flat',padx=10,pady=7,cursor='hand2')
    def choose(self,key):
        if self.running:return
        if self.team!=key:self.memory_ids=[];self.role_models={};self.output_contract=None
        self.team=key
        for k,b in self.buttons.items():b.configure(bg='#20365A' if k==key else BG,highlightbackground=BLUE if k==key else EDGE)
        self.roles.configure(text='  →  '.join(core.TEAMS[key][2:])+'\n→  Delivery editor',wraplength=400)
    def refresh(self):
        if self.refreshing:return
        self.refreshing=True
        def worker():
            try:self.q.put(('models',(core.models(),None)))
            except Exception as ex:self.q.put(('models',([],str(ex))))
        threading.Thread(target=worker,daemon=True).start()
    def add_files(self):
        if self.running or self.planning:return
        paths=filedialog.askopenfilenames(title='Arquivos de contexto',filetypes=[('Supported files','*.txt *.md *.csv *.json *.py *.js *.html')])
        for raw in paths:
            try:
                p=Path(raw)
                if len(self.files)>=5:break
                if str(p).startswith(('\\\\','//')):raise ValueError('Copie o arquivo de rede para uma pasta local antes de importar.')
                if p.suffix.lower() not in ('.txt','.md','.csv','.json','.py','.js','.html') or p.stat().st_size>65536:raise ValueError('Arquivo incompatível ou acima de 64 KiB.')
                dest=core.WORK/(p.stem+'-'+core.uuid.uuid4().hex[:8]+p.suffix)
                with p.open('rb') as source:raw=source.read(65537)
                if len(raw)>65536:raise ValueError('Arquivo acima de 64 KiB.')
                core.vault.write(dest,raw);self.files.append(dest.name)
            except Exception as ex:messagebox.showwarning('Arquivo',str(ex))
        self.filelabel.configure(text=' • '.join(self.files)[:120] or 'Nenhum arquivo selecionado')
    def set_tools(self):
        if self.running or self.pulling or self.planning:return
        win=tk.Toplevel(self.root);win.title('Ferramentas locais autorizadas');win.geometry('690x480');win.configure(bg=BG)
        self.label(win,'Plano de operações explícito',TEXT,16).pack(anchor='w',padx=14,pady=10)
        self.label(win,'Somente arquivos anexados. source=0 é o primeiro arquivo. Sem comandos de sistema.',MUTED,10).pack(anchor='w',padx=14)
        self.label(win,'csv_select, csv_filter, csv_group_sum, json_keys, text_lines',MUTED,10).pack(anchor='w',padx=14,pady=4)
        self.label(win,'Arquivos: '+', '.join(f'{i}: {n}' for i,n in enumerate(self.files)),MUTED,9).pack(anchor='w',padx=14)
        box=tk.Text(win,bg=PANEL,fg=TEXT,insertbackground=TEXT,wrap='word');box.pack(fill='both',expand=True,padx=14,pady=10)
        box.insert('1.0',json.dumps(self.tool_plan or [{'op':'csv_group_sum','source':0,'group':'category','column':'value'}],indent=2))
        def save_tools():
            if self.planning or self.running:return
            try:
                plan=tools.validate_sources(tools.parse_plan(box.get('1.0','end')),core.inputs(list(self.files)))
                if any(x['source']>=len(self.files) for x in plan):raise ValueError('Anexe os arquivos primeiro.')
                self.tool_plan=plan;win.destroy()
            except Exception as ex:messagebox.showwarning('Ferramentas',str(ex),parent=win)
        def propose():
            if self.planning or self.running or self.pulling:return
            if self.backend_config:messagebox.showinfo('Ferramentas','Sugestão automática ainda usa apenas Ollama. Autorize um plano manual para GGUF.');return
            try:
                name=self.model.get();mode=self.mode.get();goal=self.goal.get('1.0','end').strip();items=core.inputs(list(self.files))
                if not goal or not items:raise ValueError('Preencha a missão e anexe arquivos.')
                core.allowed_model(name,self.models,mode)
            except Exception as ex:messagebox.showwarning('Ferramentas',str(ex),parent=win);return
            self.planning=True;propose_btn.configure(state='disabled')
            box.delete('1.0','end');box.insert('1.0','Gerando proposta local. Nenhuma operação será executada.')
            def worker():
                try:self.q.put(('proposal',(win,box,propose_btn,tools.propose(goal,items,name,mode,core.generate),None)))
                except Exception as ex:self.q.put(('proposal',(win,box,propose_btn,None,str(ex))))
            threading.Thread(target=worker,daemon=True).start()
        propose_btn=self.btn(win,'Sugerir com IA',propose);propose_btn.pack(side='left',padx=10,pady=10)
        self.btn(win,'Autorizar plano',save_tools,BLUE,BG).pack(side='left',padx=14,pady=10)
        self.btn(win,'Remover plano',lambda:(setattr(self,'tool_plan',[]),win.destroy())).pack(side='left',pady=10)
    def set_contract(self):
        if self.running or self.planning:return
        win=tk.Toplevel(self.root);win.title('Contrato de saída');win.geometry('680x490');win.configure(bg=BG)
        self.label(win,'Validação estruturada',TEXT,16).pack(anchor='w',padx=14,pady=10)
        self.label(win,'JSON: chaves e tipos exatos; limite de palavras; cálculo financeiro opcional.',MUTED,10).pack(anchor='w',padx=14)
        box=tk.Text(win,bg=PANEL,fg=TEXT,insertbackground=TEXT,wrap='word');box.pack(fill='both',expand=True,padx=14,pady=10)
        spec=self.output_contract if self.output_contract is not None else contracts.infer(self.goal.get('1.0','end'),self.team)
        box.insert('1.0',json.dumps(spec,ensure_ascii=False,indent=2))
        def save():
            try:self.output_contract=contracts.validate(contracts.read_json(box.get('1.0','end')));win.destroy()
            except Exception as ex:messagebox.showwarning('Contrato',str(ex),parent=win)
        def finance():
            box.delete('1.0','end');box.insert('1.0',json.dumps({'json_fields':{k:'number' for k in contracts.FIN_FIELDS},'finance':{'unit_cost':0,'unit_price':1,'quantity':1}},indent=2))
        self.btn(win,'Modelo financeiro (edite valores)',finance).pack(anchor='w',padx=14)
        self.btn(win,'Salvar contrato',save,BLUE,BG).pack(side='left',padx=14,pady=10)
        self.btn(win,'Voltar à detecção automática',lambda:(setattr(self,'output_contract',None),win.destroy())).pack(side='left',pady=10)
    def configure_workflow(self):
        if self.running or self.planning or self.pulling:return
        if self.backend_config:messagebox.showinfo('Workflow','Fluxos multi-equipe usam Ollama nesta beta.');return
        goal=self.goal.get('1.0','end').strip();name=self.model.get();mode=self.mode.get()
        try:
            if not 1<=len(goal)<=2000:raise ValueError('Defina uma missão de até 2000 caracteres.')
            core.allowed_model(name,self.models,mode)
        except Exception as ex:messagebox.showwarning('Workflow',str(ex));return
        win=tk.Toplevel(self.root);win.title('Workflow multi-equipe');win.geometry('780x530');win.configure(bg=BG);win.transient(self.root);win.grab_set()
        self.label(win,'Orquestração entre equipes',TEXT,16).pack(anchor='w',padx=14,pady=10)
        self.label(win,'Até 5 tarefas sequenciais. Sem arquivos, sandbox, ferramentas ou memória da missão comum.',MUTED,10).pack(anchor='w',padx=14)
        self.label(win,'Modelo: '+name+' | Perfil: '+mode,MUTED,10).pack(anchor='w',padx=14,pady=4)
        box=tk.Text(win,bg=PANEL,fg=TEXT,insertbackground=TEXT,wrap='word');box.pack(fill='both',expand=True,padx=14,pady=10)
        example=[{'id':'draft','team':'creator','goal':goal[:600],'depends_on':[],'criteria':[]},{'id':'review','team':'auditor','goal':'Review the prior draft; identify concrete issues.','depends_on':['draft'],'criteria':[]}]
        box.insert('1.0',json.dumps(example,ensure_ascii=False,indent=2))
        bar=tk.Frame(win,bg=BG);bar.pack(fill='x',padx=14,pady=10)
        def propose():
            if self.planning or self.running or self.pulling:return
            self.planning=True;proposal_btn.configure(state='disabled');approve_btn.configure(state='disabled')
            box.delete('1.0','end');box.insert('1.0','Gerando proposta local. Nenhuma tarefa será executada.')
            def worker():
                try:self.q.put(('workflow_proposal',(win,box,proposal_btn,approve_btn,workflows.proposal(goal,name,mode,core.generate),None)))
                except Exception as ex:self.q.put(('workflow_proposal',(win,box,proposal_btn,approve_btn,None,str(ex))))
            threading.Thread(target=worker,daemon=True).start()
        def approve():
            if self.planning or self.running or self.pulling:return
            try:
                plan=workflows.parse(box.get('1.0','end'));self.activation.require([t['team'] for t in plan]);w=workflows.make(goal,name,mode,plan)
                core.allowed_model(name,core.models(),mode)
            except Exception as ex:messagebox.showwarning('Workflow',str(ex),parent=win);return
            summary='\n'.join(t['id']+' · '+t['team']+' · '+t['goal'] for t in plan)
            if not messagebox.askyesno('Autorizar workflow','Executar '+str(len(plan))+' tarefas (até '+str(5*len(plan))+' inferências)?\n\n'+summary,parent=win):return
            w['approved']=True;w['approved_at']=time.time();win.destroy()
            self.job=w;self.selected=w;self.running=True;self.cancelbtn.configure(state='normal');self.roles.configure(text='Workflow: '+' → '.join(t['team'] for t in plan),wraplength=400)
            def worker():
                seq=router.Sequential(core.ollama,core.allowed_model,core.models,core.generate,lambda:w.get('cancel',False))
                workflows.execute(w,core,seq)
            self.mission_thread=threading.Thread(target=worker,daemon=True);self.mission_thread.start()
        proposal_btn=self.btn(bar,'Sugerir plano com IA',propose);proposal_btn.pack(side='left')
        approve_btn=self.btn(bar,'Autorizar e executar',approve,BLUE,BG);approve_btn.pack(side='right')
    def set_role_models(self):
        if self.running or self.planning or self.pulling:return
        if self.backend_config:messagebox.showinfo('Einward','Modelos por agente disponíveis somente com Ollama nesta versão.');return
        win=tk.Toplevel(self.root);win.title('Modelos por agente');win.geometry('650x370');win.configure(bg=BG)
        self.label(win,'Modelos por agente',TEXT,16).pack(anchor='w',padx=14,pady=10)
        self.label(win,'Carregamento sequencial; modelo anterior liberado antes de uma troca.',MUTED,10).pack(anchor='w',padx=14)
        boxes={};names=['Padrão']+[x['name'] for x in self.models]
        for key,label in zip(router.ROLES,list(core.TEAMS[self.team][2:])+['Delivery editor']):
            row=tk.Frame(win,bg=BG);row.pack(fill='x',padx=14,pady=5)
            self.label(row,label,TEXT,10).pack(side='left')
            box=ttk.Combobox(row,state='readonly',values=names,width=30);box.set(self.role_models.get(key,'Padrão'));box.pack(side='right');boxes[key]=box
        team=self.team
        def save():
            if self.running or self.team!=team:return
            try:self.role_models=router.validate({k:b.get() for k,b in boxes.items() if b.get()!='Padrão'},self.models);win.destroy()
            except Exception as ex:messagebox.showwarning('Einward',str(ex),parent=win)
        self.btn(win,'Salvar configuração',save,BLUE,BG).pack(anchor='e',padx=14,pady=12)
    def manage_memory(self):
        if self.running or self.planning:return
        team=self.team;store=Memory(core.ROOT/'team-memory.sqlite3')
        win=tk.Toplevel(self.root);win.title('Memória da equipe');win.geometry('690x530');win.configure(bg=BG)
        self.label(win,'Memória local · '+team,TEXT,16).pack(anchor='w',padx=14,pady=10)
        self.label(win,'Selecione até 3 notas para a próxima missão. Não há inclusão automática.',MUTED,10).pack(anchor='w',padx=14)
        lb=tk.Listbox(win,selectmode='extended',exportselection=False,bg=PANEL,fg=TEXT,selectbackground='#334F78',height=7);lb.pack(fill='x',padx=14,pady=7)
        title=tk.Entry(win,bg=PANEL,fg=TEXT,insertbackground=TEXT);title.pack(fill='x',padx=14,pady=3)
        body=tk.Text(win,height=7,bg=PANEL,fg=TEXT,insertbackground=TEXT,wrap='word');body.pack(fill='both',expand=True,padx=14,pady=5)
        rows=[]
        def reload():
            rows[:]=store.list(team);lb.delete(0,'end')
            for i,n in enumerate(rows):
                lb.insert('end',n['title'])
                if n['id'] in self.memory_ids:lb.selection_set(i)
        def preview(event=None):
            sel=lb.curselection()
            if len(sel)==1:
                n=rows[sel[0]];title.delete(0,'end');title.insert(0,n['title']);body.delete('1.0','end');body.insert('1.0',n['body'])
        def add():
            try:store.add(team,title.get(),body.get('1.0','end'));reload()
            except Exception as ex:messagebox.showwarning('Memória',str(ex),parent=win)
        def remove():
            if not messagebox.askyesno('Memória','Excluir notas selecionadas? Cópias em missões anteriores permanecem.',parent=win):return
            for i in lb.curselection():
                ident=rows[i]['id'];store.delete(team,ident)
                if ident in self.memory_ids:self.memory_ids.remove(ident)
            reload()
        def use():
            if team!=self.team or self.running:messagebox.showwarning('Memória','Equipe alterada ou missão em andamento.',parent=win);return
            ids=[rows[i]['id'] for i in lb.curselection()]
            if len(ids)>3:messagebox.showwarning('Memória','Selecione no máximo 3 notas.',parent=win);return
            self.memory_ids=ids;win.destroy()
        bar=tk.Frame(win,bg=BG);bar.pack(fill='x',padx=14,pady=10)
        self.btn(bar,'Salvar nova nota',add).pack(side='left');self.btn(bar,'Excluir',remove).pack(side='left',padx=5);self.btn(bar,'Usar seleção',use,BLUE,BG).pack(side='right')
        lb.bind('<<ListboxSelect>>',preview);reload()
    def set_sandbox(self):
        if self.running or self.team!='developer':messagebox.showinfo('Einward','Selecione Developer.');return
        win=tk.Toplevel(self.root);win.title('Sandbox Python');win.geometry('660x420');win.configure(bg=BG)
        self.label(win,'Testes em contêiner isolado',TEXT,16).pack(anchor='w',padx=14,pady=10)
        self.label(win,'Docker Desktop Linux + imagem Python fixa. Sem rede ou volumes do host.',MUTED,10).pack(anchor='w',padx=14)
        box=tk.Text(win,bg=PANEL,fg=TEXT,insertbackground=TEXT,wrap='word');box.pack(fill='both',expand=True,padx=14,pady=10)
        box.insert('1.0',json.dumps(self.sandbox_spec or {'function':'reverse','cases':[{'args':['abc'],'expected':'cba'},{'args':[[]],'expected':[]}]},indent=2))
        def save():
            try:self.sandbox_spec=sandbox.parse_spec(box.get('1.0','end'));win.destroy()
            except Exception as ex:messagebox.showwarning('Sandbox',str(ex),parent=win)
        self.btn(win,'Salvar testes',save,BLUE,BG).pack(side='left',padx=14,pady=10)
        self.btn(win,'Remover testes',lambda:(setattr(self,'sandbox_spec',None),win.destroy())).pack(side='left',pady=10)
    def set_tests(self):
        if self.running or self.team!='developer':
            messagebox.showinfo('Einward','Selecione Developer e aguarde o fim da missão.');return
        win=tk.Toplevel(self.root);win.title('Testes de comportamento');win.geometry('640x390');win.configure(bg=BG)
        self.label(win,'Testes aritméticos restritos',TEXT,16).pack(anchor='w',padx=14,pady=10)
        self.label(win,'Somente uma função com retorno aritmético. Nenhum código Python é executado.',MUTED,10).pack(anchor='w',padx=14)
        box=tk.Text(win,bg=PANEL,fg=TEXT,insertbackground=TEXT,wrap='word');box.pack(fill='both',expand=True,padx=14,pady=10)
        box.insert('1.0',json.dumps(self.arithmetic_spec or {'function':'add','cases':[{'args':[2,3],'expected':5},{'args':[-1,1],'expected':0}]},indent=2))
        def save_tests():
            try:self.arithmetic_spec=arithmetic.parse_spec(box.get('1.0','end'));win.destroy()
            except Exception as ex:messagebox.showwarning('Testes',str(ex),parent=win)
        self.btn(win,'Salvar testes',save_tests,BLUE,BG).pack(side='left',padx=14,pady=10)
        self.btn(win,'Remover testes',lambda:(setattr(self,'arithmetic_spec',None),win.destroy())).pack(side='left',pady=10)
    def clear_files(self):
        if not self.running and not self.planning:self.files=[];self.tool_plan=[];self.filelabel.configure(text='Nenhum arquivo selecionado')
    def start(self):
        if self.running or self.pulling or self.planning:return
        try:
            name=self.model.get();mode=self.mode.get();goal=self.goal.get('1.0','end').strip()
            self.activation.require([self.team])
            if self.backend_config:name=Path(self.backend_config[1]).name
            else:
                core.allowed_model(name,self.models,mode)
                router.validate(self.role_models,self.models)
            self.job=core.make_job(self.team,goal,name,mode,list(self.files),[x.strip() for x in self.criteria.get().split(';') if x.strip()],self.arithmetic_spec if self.team=='developer' else None,self.tool_plan,self.sandbox_spec if self.team=='developer' else None,list(self.memory_ids),self.role_models if not self.backend_config else {},self.output_contract)
        except Exception as ex:messagebox.showwarning('Einward',str(ex));return
        config=self.backend_config;job=self.job;job['backend']='llama.cpp' if config else 'ollama'
        if job.get('output_contract',{}).get('finance'):
            if not messagebox.askyesno('Confirmar cálculo financeiro','Usar estes valores unitários e quantidade?\n'+json.dumps(job['output_contract']['finance'],ensure_ascii=False,indent=2)):return
        if job.get('role_models') and not config:
            if not messagebox.askyesno('Alternância de modelos','Esta missão poderá descarregar modelos usados por ela no Ollama. Não use outros clientes Ollama simultaneamente. Continuar?'):return
        if job.get('tool_plan'):
            preview=json.dumps([dict(t,filename=job['inputs'][t['source']]['name']) for t in job['tool_plan']],ensure_ascii=False,indent=2)
            if not messagebox.askyesno('Autorizar nesta missão','Executar as seguintes operações locais?\n\n'+preview):self.job=None;return
        job['tool_approval']={'confirmed':bool(job.get('tool_plan')),'timestamp':time.time()}
        if job.get('sandbox_spec'):
            if config:messagebox.showwarning('Sandbox','Nesta beta use Ollama para testes Docker; evite concorrência de memória com GGUF.');return
            if not messagebox.askyesno('Execução isolada','Autorizar execução do Python gerado em um contêiner local sem rede e sem volumes? O isolamento não é garantia absoluta.'):return
            job['sandbox_approved']=True
        self.memory_ids=[];self.output_contract=None
        self.running=True;self.selected=self.job;self.runbtn.configure(state='disabled');self.cancelbtn.configure(state='normal');self.status.configure(text='Iniciando…')
        def worker():
            try:
                if config:
                    exe,model,gpu=config
                    with LocalBackend(exe,model,core.memory,core.MODES[job['mode']][0],gpu,lambda:job.get('cancel',False)) as backend:
                        core.execute(job,backend.generate)
                elif job.get('role_models'):
                    seq=router.Sequential(core.ollama,core.allowed_model,core.models,core.generate,lambda:job.get('cancel',False))
                    core.execute(job,seq)
                else:core.execute(job)
            except Exception as ex:
                job['status']='cancelled' if job.get('cancel') else 'failed';job['error']=str(ex);job['active']=None;job['finished']=time.time();core.save(job)
        self.mission_thread=threading.Thread(target=worker,daemon=True);self.mission_thread.start()
    def cancel(self):
        if self.running:self.job['cancel']=True;self.cancelbtn.configure(state='disabled')
    def render(self,j):
        steps=list(j.get('steps',[]));self.progress['maximum']=len(j['plan']) if j.get('team')=='workflow' else max(4,len(steps));self.progress['value']=len(j.get('tasks',{})) if j.get('team')=='workflow' else len(steps);self.status.configure(text=j['status']+'  ·  '+str(j.get('active') or ''),fg=TEAL if j['status']!='failed' else '#FBBF84')
        parts=[]
        if j.get('team')=='workflow':
            parts.append('WORKFLOW / '+ '\n'.join(t['id']+' · '+t['team']+' · '+j.get('tasks',{}).get(t['id'],{}).get('state','pending') for t in j['plan']))
        for t in j.get('tool_results',[]):parts.append('FERRAMENTA / '+t['op']+'\n'+json.dumps(t['summary'],ensure_ascii=False)+'\nArquivo: '+t['name'])
        for s in steps:parts.append(s['role'].upper()+'  /  '+s.get('model','')+'  /  '+str(s['seconds'])+' s\n'+s['text'])
        if j.get('error'):parts.append('ERROR: '+j['error'])
        if j.get('verification'):
            parts.append('AUDITORIA  /  '+j['verification']['quality']+'\n'+'\n'.join(('PASS' if c['passed'] else 'FAIL')+' · '+c['check']+' · '+c['scope'] for c in j['verification']['checks']))
        if j.get('verification'):
            for c in j['verification']['checks']:
                if c.get('details'):parts.append('TEST CASES\n'+json.dumps(c['details'],ensure_ascii=False,indent=2))
        txt='\n\n'.join(parts);self.output.configure(state='normal');self.output.delete('1.0','end');self.output.insert('1.0',txt);self.output.configure(state='disabled');self.output.see('end')
    def tick(self):
        while not self.q.empty():
            kind,payload=self.q.get_nowait()
            if kind=='update_result':
                self.update_busy=False
                info,err=payload
                if err:messagebox.showwarning('Atualizações','Não foi possível consultar GitHub: '+err)
                elif not info:messagebox.showinfo('Atualizações','Nenhuma versão mais recente encontrada no canal atual.')
                elif messagebox.askyesno('Atualizações','Nova versão: '+info['tag']+'\nSHA-256 informado pelo GitHub: '+str(info['digest'] or 'indisponível')+'\nAbrir página oficial? O instalador não é assinado nesta beta.'):
                    __import__('webbrowser').open(info['url'])
                continue
            if kind=='workflow_proposal':
                self.planning=False
                win,box,proposal_btn,approve_btn,plan,err=payload
                if win.winfo_exists():
                    proposal_btn.configure(state='normal');approve_btn.configure(state='normal');box.delete('1.0','end');box.insert('1.0',json.dumps(plan,ensure_ascii=False,indent=2) if err is None else 'Proposta recusada: '+err)
                continue
            if kind=='proposal':
                self.planning=False
                win,box,btn,plan,err=payload
                if win.winfo_exists():
                    btn.configure(state='normal');box.delete('1.0','end');box.insert('1.0',json.dumps(plan,ensure_ascii=False,indent=2) if err is None else 'Proposta recusada: '+err)
                continue
            if kind=='pull_status':
                if hasattr(self,'pull_status') and self.pull_status.winfo_exists():self.pull_status.configure(text=payload)
                continue
            if kind=='pull_done':
                self.pulling=False;self.refresh();self.health.configure(text=payload);continue
            models,err=payload;self.refreshing=False;self.models=models;old=self.model.get();names=[x['name'] for x in models];self.model['values']=names
            if old in names:self.model.set(old)
            elif names:self.model.set(manager.recommended(models,core.memory()['free_gib']) or names[0])
            else:self.model.set('')
            self.health.configure(text='● Motor local conectado' if not err else 'Ollama indisponível',fg=TEAL if not err else '#FBBF84')
            if err:self.status.configure(text='Instale/inicie o Ollama para usar as equipes.')
        m=core.hardware();self.hw.configure(text=str(m['free_gib'])+' GiB livres  /  '+str(m['total_gib'])+' GiB RAM  /  '+m['profile'])
        if self.selected:
            sig=(self.selected.get('status'),self.selected.get('active'),len(self.selected.get('steps',[])),len(self.selected.get('tasks',{})))
            if getattr(self,'sig',None)!=sig:self.sig=sig;self.render(self.selected)
        if self.running and self.job.get('status') in ('completed','failed','cancelled','needs_revision') and (self.mission_thread is None or not self.mission_thread.is_alive()):self.running=False;self.cancelbtn.configure(state='disabled')
        self.runbtn.configure(state='normal' if (self.models or self.backend_config) and not self.running and not self.pulling and not self.planning else 'disabled')
        self.root.after(350,self.tick)
    def configure_backend(self):
        if self.running or self.pulling or self.planning:return
        if self.backend_config:
            if messagebox.askyesno('Motor','Voltar para Ollama?'):
                self.backend_config=None;self.backend_label.configure(text='Motor: Ollama')
            return
        if not messagebox.askyesno('Motor experimental','Selecione somente um llama-server.exe de origem confiável. O motor inicia um processo local com seu usuário. Continuar?'):return
        exe=filedialog.askopenfilename(title='Runtime confiável',filetypes=[('llama-server.exe','llama-server.exe')])
        if not exe:return
        model=filedialog.askopenfilename(title='Modelo GGUF local',filetypes=[('GGUF','*.gguf'),('Todos os arquivos','*.*')])
        if not model:return
        gpu=99 if messagebox.askyesno('Offload experimental','Solicitar offload GPU? Não garante alocação de camadas.') else 0
        try:
            m=core.memory();r=planner.inspect_gguf(model,m['free_gib'],m['total_gib'],core.MODES[self.mode.get()][0])
            if not r['eligible'] or m['free_gib']<5.5:raise ValueError('Pré-análise conservadora bloqueou o modelo.')
            LocalBackend(exe,model,core.memory,core.MODES[self.mode.get()][0],gpu)
            self.backend_config=(exe,model,gpu);self.backend_label.configure(text='Motor: GGUF experimental · '+Path(model).name[:35])
        except Exception as ex:messagebox.showwarning('GGUF',str(ex))
    def inspect_model(self):
        if self.running or self.pulling or self.planning:return
        f=filedialog.askopenfilename(title='Analisar modelo GGUF (sem carregar)',filetypes=[('GGUF','*.gguf')])
        if not f:return
        try:
            m=core.memory();r=planner.inspect_gguf(f,m['free_gib'],m['total_gib'],core.MODES[self.mode.get()][0])
            detail=directory.inspect(f)
            extra=('\nEspecialistas: '+str(detail['routed_expert_count'])+' / ativos: '+str(detail['active_experts'])+'\nPesos roteados: '+str(detail['expert_tensor_span_gib'])+' GiB') if detail['routed_expert_count'] else ''
            messagebox.showinfo('Pré-análise GGUF',f"{r['name']}\nPesos: {r['weights_gib']} GiB\nOrçamento conservador: {r['available_gib']} GiB\n"+('Elegível para avaliação controlada.' if r['eligible'] else 'Bloqueado por orçamento de memória.')+'\nNão é uma garantia de inferência.'+extra)
        except Exception as ex:messagebox.showwarning('GGUF',str(ex))
    def manage_models(self):
        if self.running or self.pulling or self.planning:return
        win=tk.Toplevel(self.root);win.title('Einward | Modelos locais');win.geometry('570x330');win.configure(bg=BG)
        self.label(win,'Biblioteca de modelos',TEXT,18).pack(anchor='w',padx=16,pady=12)
        self.label(win,'Download pelo Ollama oficial. Sem API paga. Tamanhos estimados.',MUTED,10).pack(anchor='w',padx=16)
        sel=ttk.Combobox(win,state='readonly',values=list(manager.CATALOG));sel.set('qwen3:1.7b');sel.pack(fill='x',padx=16,pady=10)
        self.pull_status=self.label(win,'Selecione um modelo.',TEAL,10);self.pull_status.pack(anchor='w',padx=16)
        def begin():
            if self.running or self.pulling or self.planning:return
            name=sel.get(); size,ram,tier=manager.CATALOG[name]
            if core.memory()['total_gib']+0.5<ram:
                messagebox.showwarning('Einward','Hardware abaixo do perfil recomendado.');return
            if not messagebox.askyesno('Download','Baixar '+name+' (~'+str(size)+' GiB)?'):return
            self.pulling=True;self.pull_cancel=False;download.configure(state='disabled')
            def worker():
                try:
                    ok=manager.pull(name,lambda status,n,total:self.q.put(('pull_status',status+(' · '+str(int(100*n/total))+'%' if total else ''))),lambda:self.pull_cancel)
                    msg='Download concluído.' if ok else 'Download cancelado.'
                except Exception as ex:msg='Falha no download: '+str(ex)
                self.q.put(('pull_done',msg));self.q.put(('pull_status',msg))
            threading.Thread(target=worker,daemon=True).start()
        download=self.btn(win,'Baixar modelo',begin,BLUE,BG);download.pack(anchor='w',padx=16,pady=12)
        self.btn(win,'Cancelar download',lambda:setattr(self,'pull_cancel',True)).pack(anchor='w',padx=16)
        self.btn(win,'Obter Ollama oficial',lambda:__import__('webbrowser').open('https://ollama.com/download/windows')).pack(anchor='w',padx=16,pady=8)
    def open_history(self):
        if self.running:return
        win=tk.Toplevel(self.root);win.title('Einward | Histórico');win.configure(bg=BG);win.geometry('680x420')
        rows=[]
        for p in sorted(core.DATA.glob('*.json'),key=lambda x:x.stat().st_mtime,reverse=True)[:100]:
            try:rows.append(core.vault.load_job(p))
            except Exception:pass
        lb=tk.Listbox(win,bg=PANEL,fg=TEXT,selectbackground=EDGE,relief='flat');lb.pack(fill='both',expand=True,padx=15,pady=15)
        for j in rows:lb.insert('end',j['status']+' · '+j['team']+' · '+j['goal'][:85])
        def pick():
            if lb.curselection():self.selected=rows[lb.curselection()[0]];self.sig=None;self.render(self.selected);win.destroy()
        self.btn(win,'Abrir missão',pick).pack(pady=8);lb.bind('<Double-1>',lambda e:pick())
    def open_deliveries(self):
        if self.running or self.planning:return
        job=self.selected or self.job
        if not job or not job.get('artifacts'):messagebox.showinfo('Entregas','Abra uma missão concluída no histórico para exportar.');return
        if not messagebox.askyesno('Exportar arquivos','Os arquivos exportados estarão SEM criptografia. Código e HTML gerados podem conter conteúdo inseguro. Revise antes de executar ou abrir. Continuar?'):return
        dest=filedialog.askdirectory(title='Escolher pasta de exportação')
        if not dest:return
        try:
            base=Path(dest).resolve()
            if base==core.ROOT.resolve() or core.ROOT.resolve() in base.parents:raise ValueError('Escolha uma pasta externa aos dados privados.')
            source=core.vault.leaf(core.ART,core.vault.job_id(job['id']))
            files=[]
            for item in job['artifacts']:
                name=item['name'];data=core.vault.read(core.vault.leaf(source,name))
                if core.hashlib.sha256(data).hexdigest()!=item['sha256']:raise ValueError('Integridade da entrega inválida.')
                files.append((name,data))
            target=core.vault.leaf(base,'Einward-'+job['id']);target.mkdir(exist_ok=False)
            for name,data in files:
                with core.vault.leaf(target,name).open('xb') as f:f.write(data)
            messagebox.showinfo('Entregas','Exportação concluída em '+str(target))
        except Exception as ex:messagebox.showwarning('Exportação',str(ex))
    def protect_old_data(self):
        if self.running or self.planning or self.pulling:return
        if not core.vault.ENABLED:messagebox.showinfo('Privacidade','Use o aplicativo Windows empacotado para criptografia.');return
        if not messagebox.askyesno('Proteger histórico anterior','Criptografar arquivos antigos e notas com DPAPI da sua conta Windows? Guarde cópia segura antes de migrar. Exportações e backups externos não serão alterados.'):return
        try:
            n,fail=core.vault.migrate_tree(core.ROOT)
            notes=Memory(core.ROOT/'team-memory.sqlite3').migrate()
            messagebox.showinfo('Privacidade',f'Arquivos protegidos: {n}. Notas: {notes}. Itens não migrados: {fail}. Cópias antigas, backups e espaço livre do disco podem conter dados anteriores.')
        except Exception as ex:messagebox.showwarning('Privacidade',str(ex))
    def close(self):
        if self.running or self.pulling or self.planning:
            messagebox.showinfo('Einward','Cancele a missão e aguarde a etapa atual terminar antes de fechar.');return
        self.root.destroy()
def main():
    import ctypes, os
    root=tk.Tk()
    if os.name=='nt':
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        kernel.CreateMutexW.restype=ctypes.c_void_p
        mutex=kernel.CreateMutexW(None,False,'Local\\EinwardNativeClient')
        if not mutex or ctypes.get_last_error()==183:
            root.withdraw();messagebox.showinfo('Einward','O aplicativo já está aberto.');root.destroy();return
    core.recover_interrupted();app=App(root);root.mainloop()
if __name__=='__main__':main()
