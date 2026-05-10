import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import threading
import sys
import os

from dotenv import set_key, load_dotenv
import importlib

import database
import youtube_search
import email_sender
import config


class TextRedirector:
    def __init__(self, widget):
        self.widget = widget

    def write(self, text):
        self.widget.after(0, self._append, text)

    def _append(self, text):
        self.widget.configure(state='normal')
        self.widget.insert(tk.END, text)
        self.widget.see(tk.END)
        self.widget.configure(state='disabled')

    def flush(self):
        pass


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('YouTube 이메일 수집 & 발송 도구')
        self.geometry('900x780')
        self.resizable(True, True)
        self.configure(bg='#f0f0f0')

        style = ttk.Style(self)
        style.theme_use('clam')
        style.configure('Accent.TButton', font=('Malgun Gothic', 10, 'bold'), foreground='white', background='#2e7d32')
        style.map('Accent.TButton', background=[('active', '#1b5e20')])

        database.init_db()
        self._build_ui()
        sys.stdout = TextRedirector(self.log_text)
        self._refresh_status()

    def _build_ui(self):
        # Notebook
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill='both', expand=False, padx=10, pady=(10, 5))
        self.notebook.bind('<<NotebookTabChanged>>', self._on_tab_change)

        tab1 = ttk.Frame(self.notebook)
        self.notebook.add(tab1, text='   검색 & 발송   ')
        self._build_search_tab(tab1)

        tab2 = ttk.Frame(self.notebook)
        self.notebook.add(tab2, text='   채널 목록   ')
        self._build_list_tab(tab2)

        tab3 = ttk.Frame(self.notebook)
        self.notebook.add(tab3, text='   설정   ')
        self._build_settings_tab(tab3)

        # Log area
        log_frame = ttk.LabelFrame(self, text=' 실행 로그 ')
        log_frame.pack(fill='both', expand=True, padx=10, pady=5)

        self.log_text = scrolledtext.ScrolledText(
            log_frame, height=10, state='disabled',
            font=('Consolas', 9), bg='#1e1e1e', fg='#d4d4d4',
            insertbackground='white'
        )
        self.log_text.pack(fill='both', expand=True, padx=5, pady=5)

        # Status bar
        self.status_var = tk.StringVar(value='준비')
        ttk.Label(self, textvariable=self.status_var, relief='sunken',
                  anchor='w', padding=(8, 3)).pack(fill='x', padx=10, pady=(0, 8))

    def _build_search_tab(self, parent):
        # 검색 설정
        sf = ttk.LabelFrame(parent, text=' 검색 설정 ')
        sf.pack(fill='x', padx=10, pady=(8, 4))

        ttk.Label(sf, text='검색 키워드:').grid(row=0, column=0, sticky='w', padx=12, pady=6)
        self.keyword_var = tk.StringVar(value='브이로그')
        ttk.Entry(sf, textvariable=self.keyword_var, width=22).grid(row=0, column=1, padx=5, pady=6, sticky='w')

        ttk.Label(sf, text='최소 구독자:').grid(row=0, column=2, sticky='w', padx=12, pady=6)
        self.min_sub_var = tk.StringVar(value='10000')
        ttk.Entry(sf, textvariable=self.min_sub_var, width=12).grid(row=0, column=3, padx=5, pady=6, sticky='w')

        ttk.Label(sf, text='최대 구독자:').grid(row=0, column=4, sticky='w', padx=12, pady=6)
        self.max_sub_var = tk.StringVar(value='100000')
        ttk.Entry(sf, textvariable=self.max_sub_var, width=12).grid(row=0, column=5, padx=5, pady=6, sticky='w')

        ttk.Label(sf, text='최대 영상 수:').grid(row=0, column=6, sticky='w', padx=12, pady=6)
        self.max_results_var = tk.StringVar(value='500')
        ttk.Entry(sf, textvariable=self.max_results_var, width=8).grid(row=0, column=7, padx=5, pady=6, sticky='w')

        # 이메일 설정
        ef = ttk.LabelFrame(parent, text=' 이메일 설정 ')
        ef.pack(fill='both', expand=True, padx=10, pady=4)
        ef.rowconfigure(1, weight=1)
        ef.columnconfigure(1, weight=1)

        ttk.Label(ef, text='이메일 제목:').grid(row=0, column=0, sticky='w', padx=12, pady=6)
        self.subject_var = tk.StringVar(value='도어카운티 커피 협업 제안 드립니다')
        ttk.Entry(ef, textvariable=self.subject_var, width=70).grid(row=0, column=1, padx=5, pady=6, sticky='ew')

        ttk.Label(ef, text='이메일 본문:').grid(row=1, column=0, sticky='nw', padx=12, pady=6)

        body_wrap = ttk.Frame(ef)
        body_wrap.grid(row=1, column=1, padx=5, pady=6, sticky='nsew')

        self.body_text = tk.Text(body_wrap, font=('Malgun Gothic', 9), wrap='word', relief='flat', bd=1)
        vsb = ttk.Scrollbar(body_wrap, command=self.body_text.yview)
        self.body_text.configure(yscrollcommand=vsb.set)
        self.body_text.pack(side='left', fill='both', expand=True)
        vsb.pack(side='right', fill='y')

        try:
            with open('body.txt', encoding='utf-8') as f:
                self.body_text.insert('1.0', f.read())
        except FileNotFoundError:
            pass

        # 버튼
        btn_frame = ttk.Frame(parent)
        btn_frame.pack(fill='x', padx=10, pady=8)

        self.btn_search = ttk.Button(btn_frame, text='검색만', command=self._run_search, width=14)
        self.btn_search.pack(side='left', padx=5)

        self.btn_send = ttk.Button(btn_frame, text='발송만 (대기중)', command=self._run_send, width=16)
        self.btn_send.pack(side='left', padx=5)

        self.btn_all = ttk.Button(btn_frame, text='검색 + 자동발송', command=self._run_all,
                                  width=16, style='Accent.TButton')
        self.btn_all.pack(side='left', padx=5)

    def _build_list_tab(self, parent):
        toolbar = ttk.Frame(parent)
        toolbar.pack(fill='x', padx=10, pady=8)

        ttk.Button(toolbar, text='새로고침', command=self._refresh_list).pack(side='left', padx=4)
        ttk.Button(toolbar, text='실패 -> 재시도 (pending으로 변경)', command=self._retry_failed).pack(side='left', padx=4)

        cols = ('no', 'name', 'subs', 'email', 'status')
        self.tree = ttk.Treeview(parent, columns=cols, show='headings', selectmode='browse')
        self.tree.heading('no', text='번호')
        self.tree.heading('name', text='채널명')
        self.tree.heading('subs', text='구독자')
        self.tree.heading('email', text='이메일')
        self.tree.heading('status', text='상태')

        self.tree.column('no', width=50, anchor='center')
        self.tree.column('name', width=200)
        self.tree.column('subs', width=100, anchor='e')
        self.tree.column('email', width=260)
        self.tree.column('status', width=80, anchor='center')

        vsb = ttk.Scrollbar(parent, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)

        self.tree.pack(side='left', fill='both', expand=True, padx=(10, 0), pady=5)
        vsb.pack(side='right', fill='y', padx=(0, 10), pady=5)

        self.tree.tag_configure('sent', foreground='#2e7d32')
        self.tree.tag_configure('failed', foreground='#c62828')
        self.tree.tag_configure('pending', foreground='#e65100')

    def _build_settings_tab(self, parent):
        frame = ttk.LabelFrame(parent, text=' 환경 설정 ')
        frame.pack(fill='x', padx=30, pady=20)
        frame.columnconfigure(1, weight=1)

        fields = [
            ('YouTube API 키:', 'YOUTUBE_API_KEY', False),
            ('발신 이메일:', 'SENDER_EMAIL', False),
            ('앱 비밀번호:', 'SENDER_PASSWORD', True),
            ('SMTP 서버:', 'SMTP_HOST', False),
            ('SMTP 포트:', 'SMTP_PORT', False),
        ]

        self.settings_vars = {}
        for i, (label, key, secret) in enumerate(fields):
            ttk.Label(frame, text=label, width=16, anchor='w').grid(row=i, column=0, padx=12, pady=8, sticky='w')
            var = tk.StringVar(value=os.getenv(key, ''))
            show = '*' if secret else ''
            ttk.Entry(frame, textvariable=var, width=55, show=show).grid(row=i, column=1, padx=5, pady=8, sticky='ew')
            self.settings_vars[key] = var

        ttk.Button(parent, text='저장', command=self._save_settings, width=16).pack(pady=12)

    # ── 액션 메서드 ─────────────────────────────────────

    def _set_buttons(self, enabled):
        state = 'normal' if enabled else 'disabled'
        for btn in (self.btn_search, self.btn_send, self.btn_all):
            btn.configure(state=state)

    def _get_body_and_save(self):
        body = self.body_text.get('1.0', tk.END).strip()
        with open('body.txt', 'w', encoding='utf-8') as f:
            f.write(body)
        return body

    def _run_search(self):
        self._set_buttons(False)
        threading.Thread(target=self._do_search, daemon=True).start()

    def _do_search(self):
        try:
            youtube_search.search_channels(
                keyword=self.keyword_var.get(),
                min_subscribers=int(self.min_sub_var.get()),
                max_subscribers=int(self.max_sub_var.get()),
                max_results=int(self.max_results_var.get()),
            )
        except Exception as e:
            print(f'[오류] {e}')
        finally:
            self.after(0, self._set_buttons, True)
            self.after(0, self._refresh_status)

    def _run_send(self):
        body = self._get_body_and_save()
        subject = self.subject_var.get()
        self._set_buttons(False)
        threading.Thread(target=self._do_send, args=(subject, body), daemon=True).start()

    def _do_send(self, subject, body):
        try:
            email_sender.send_all_pending(subject=subject, body=body)
        except Exception as e:
            print(f'[오류] {e}')
        finally:
            self.after(0, self._set_buttons, True)
            self.after(0, self._refresh_status)

    def _run_all(self):
        body = self._get_body_and_save()
        subject = self.subject_var.get()
        self._set_buttons(False)
        threading.Thread(target=self._do_all, args=(subject, body), daemon=True).start()

    def _do_all(self, subject, body):
        try:
            print('=' * 50)
            print('STEP 1. 채널 검색 및 이메일 수집')
            print('=' * 50)
            saved = youtube_search.search_channels(
                keyword=self.keyword_var.get(),
                min_subscribers=int(self.min_sub_var.get()),
                max_subscribers=int(self.max_sub_var.get()),
                max_results=int(self.max_results_var.get()),
            )
            if saved == 0:
                print('\n[종료] 새로 수집된 채널이 없어 발송을 건너뜁니다.')
                return
            print('\n' + '=' * 50)
            print('STEP 2. 수집된 채널에 이메일 발송')
            print('=' * 50)
            email_sender.send_all_pending(subject=subject, body=body)
        except Exception as e:
            print(f'[오류] {e}')
        finally:
            self.after(0, self._set_buttons, True)
            self.after(0, self._refresh_status)

    def _refresh_list(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for i, ch in enumerate(database.get_all_channels(), 1):
            self.tree.insert('', 'end',
                             values=(i, ch['name'], f"{ch['subscribers']:,}", ch['email'], ch['status']),
                             tags=(ch['status'],))

    def _retry_failed(self):
        conn = database.get_conn()
        conn.execute("UPDATE channels SET status='pending' WHERE status='failed'")
        conn.commit()
        conn.close()
        print('[재시도] 실패 채널을 대기 상태로 변경했습니다.')
        self._refresh_list()
        self._refresh_status()

    def _refresh_status(self):
        stats = database.get_stats()
        self.status_var.set(
            f"전체: {stats['total']}개  |  대기: {stats['pending']}개  |  발송완료: {stats['sent']}개  |  실패: {stats['failed']}개"
        )

    def _save_settings(self):
        env_path = '.env'
        for key, var in self.settings_vars.items():
            set_key(env_path, key, var.get())
        load_dotenv(override=True)
        importlib.reload(config)
        messagebox.showinfo('저장 완료', '.env 파일에 설정이 저장되었습니다.')

    def _on_tab_change(self, event):
        tab = event.widget.tab('current', 'text').strip()
        if tab == '채널 목록':
            self._refresh_list()


if __name__ == '__main__':
    app = App()
    app.mainloop()
