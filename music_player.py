from tkinter import *
from tkinter import ttk
from datetime import datetime
import pygame
import requests
import tempfile
import atexit
import os
import json

import source_netease
import source_bilibili

for key in ["HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "ALL_PROXY", "all_proxy"]:
    os.environ.pop(key, None)

root=Tk()
root.title("music_player")
root.geometry('650x270')
pygame.mixer.init(frequency=44100,size=-16,channels=2,buffer=512)

search_source_var=StringVar(value="netease")
add_song_source_var=StringVar(value="netease")
time_get=StringVar()
now_play_music_trans_name=StringVar()
desktop_lrc_text=StringVar()
content_num=StringVar()
content_text=StringVar()
lrc_language=BooleanVar()
play_mode=BooleanVar()
content_situation=BooleanVar()

search_options=["netease","bilibili"]
add_song_options=["netease","bilibili"]
_temp_files=[]
lrc_list=[]
search_list=[]
content_list=[]

source_model={"netease":source_netease,"bilibili":source_bilibili}

one_song_total_time=0
total_content=0
offset=0
last_lrc_num=-1

auto_next_song=False
content_window=None
content_listbox=None
desktop_lrc=None
try:
    with open("music.json","r",encoding="utf-8")as f:
        music_list=json.load(f)
except FileNotFoundError:
    with open("music.json", "w",encoding="utf-8") as f:
        json.dump([], f)
        music_list=[]

with open("config.json","r",encoding="utf-8")as f:
    config_dict=json.load(f)

##主窗口函数
def lrc_output(lrc):
    global lrc_list
    num=0
    print(lrc)
    if isinstance(lrc,list):
        lrc_list=lrc
        for i in lrc_list:
            music_lrc_listbox.insert(END,f"[{int(i['time'])}]{i['text']}")
            print(i)
        print(70 * ("/" + "|"))
    elif isinstance(lrc,tuple):
        for i in lrc:
            if  len(i)>10 and i[0]=="[" and i[3]==":" and i[6]==".":
                try:
                    num=num+1
                    time=int(i[1:3])*60000+int(i[4:6])*1000+int(i[7:10])
                    lrc_list.append({"num":num,"time":time,"text":i[11:]}) 
                    music_lrc_listbox.insert(END,i)
                except ValueError:
                    num=num+1
                    time=int(i[1:3])*60000+int(i[4:6])*1000+int(i[7:9])*10
                    lrc_list.append({"num":num,"time":time,"text":i[10:]}) 
                    music_lrc_listbox.insert(END,i)
            elif len(i)>10 and i[0]=="[" and i[3]==":" and i[6]==":":
                num=num+1
                music_lrc_listbox.insert(END,i)
                time=int(i[1:3])*60000+int(i[4:6])*1000+int(i[7:9])*10
                lrc_list.append({"num":num,"time":time,"text":i[10:]}) 
            elif not "[" in i and not "]"  in i and not "." in i and len(i)>=1:
                music_lrc_listbox.insert(END,i)
                lrc_list.append({"num":0,"time":0,"text":i}) 
    
def get_new_time():
    time_get.set(datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    root.after(500,get_new_time)
def play_music():
    global one_song_total_time,song_id,auto_next_song,last_lrc_num,total_content,offset,content_list,play_mod
    pm=0
    last_lrc_num=-1
    if play_mode.get():
        pm=-1
    if pygame.mixer.music.get_busy():
         pygame.mixer.music.stop()
    lrc_list.clear()
    music_lrc_listbox.delete(0, END)
    content_list.clear()
    if content_listbox is not None and content_window.winfo_exists():
        content_listbox.delete(0, END)
    num=0
    idx=music_listbox.curselection()[0]
    song_id=music_list[idx]["song_id"]
    now_play_music_trans_name.set(f"当前播放:{music_list[idx]['trans_name']}")
    source_name=music_list[idx].get("source", "netease")
    play_mod=source_model.get(source_name)
    music_path=play_mod.get_music_url(song_id)
    pygame.mixer.music.load(music_path)
    pygame.mixer.music.play(pm)

    if lrc_language.get():
        lrc_output(play_mod.get_lrc(song_id)[1])
    else:
        lrc_output(play_mod.get_lrc(song_id)[0])
    one_song_total_time=int(pygame.mixer.Sound(music_path).get_length() * 1000)
    _temp_files.append(music_path)
    auto_next_song=True
    
    if content_situation.get() and content_listbox is not None and content_listbox.winfo_exists():
        total_content,content_list=play_mod.get_content(song_id,0,20)
        for i in content_list:
            content_listbox.insert(END,i["send"])
            content_listbox.itemconfig(END, background="", foreground="#e74c3c")
            content_listbox.insert(END,i["text"])
        offset=20
        content_num.set(f"共{total_content}条,当前共{offset}条")
def clean_up_temp_file():
    pygame.mixer.music.stop()
    pygame.mixer.quit()
    for i in _temp_files:
        try:
            os.remove(i)
        except OSError:
            pass
def add_song():
    song_id=add_song_input.get()
    mod=source_model[add_song_source_var.get()]
    song=mod.get_add_song(song_id)
    if isinstance(song, list):
        for i in song:
            music_list.append(i)
            music_listbox.insert(END,i["song_name"])
    else:
        music_list.append(song)
        music_listbox.insert(END,song["song_name"])
def add_song_from_search():
    sel=search_listbox.curselection()
    if sel:
        num=sel[0]    
        i=search_list[num]
        music_list.append({"song_name":i["song_name"],"trans_name":i["trans_name"],"song_id":i["song_id"],"source":search_source_var.get()})
        music_listbox.insert(END,f"{i['song_name']}")
def change_vol(value):
    vol=int(float(value))/100
    pygame.mixer.music.set_volume(vol)
def lrc_sync():
    global last_lrc_num
    if pygame.mixer.music.get_busy() and len(lrc_list)!=0:
        pos=pygame.mixer.music.get_pos()
        num=0
        if one_song_total_time > 0 and pos >= one_song_total_time:
            pos=pos%one_song_total_time
            num=0
        for k,item in enumerate(lrc_list):
            if item["time"]<=pos:
                num=k      
            else:
                break
        if num!=last_lrc_num:
            music_lrc_listbox.see(num)
            music_lrc_listbox.itemconfig(max(last_lrc_num,0),background="",foreground="")
            music_lrc_listbox.itemconfig(num,background="#fff3b0",foreground="#c0392b")
            desktop_lrc_text.set(lrc_list[num]["text"])
        last_lrc_num=num      
    elif (not pygame.mixer.music.get_busy() or len(lrc_list)==0 )and desktop_lrc_text.get()!="":
        desktop_lrc_text.set("")
    root.after(50,lrc_sync)
def pause():
    global auto_next_song
    pygame.mixer.music.pause()
    now_play_music_trans_name.set(f"当前播放:无")
    auto_next_song=False
def unpause():
    global auto_next_song
    pygame.mixer.music.unpause()
    auto_next_song=True
def stop():
    global auto_next_song
    pygame.mixer.music.stop()
    auto_next_song=False
    now_play_music_trans_name.set(f"当前播放:无")
def del_music():
   sel=music_listbox.curselection()
   idx=sel[0]
   del music_list[idx]
   music_listbox.delete(idx)
def save_music_list():
    with open("music.json","w",encoding="utf-8")as f:
        json.dump(music_list,f,ensure_ascii=False, indent=4)
def show_saved_music_list():
    for i in music_list:
        music_listbox.insert(END,i["song_name"])
def search():
    global search_list,search_mod
    keyword=input_keyword.get()
    search_listbox.delete(0, END)
    search_list.clear()
    source_name=search_source_var.get()
    search_mod=source_model.get(source_name)
    search_list=search_mod.get_search(keyword)
    for i in search_list:
        search_listbox.insert(END,i["song_name"])
def see_more():
    global offset,total_content,content_list
    if content_situation.get() and content_listbox is not None and content_listbox.winfo_exists():
        offset=offset+20
        total_content,new_content_list=play_mod.get_content(song_id,offset,20)
        for i in new_content_list:
            content_listbox.insert(END,f"{i['send']}")
            content_listbox.itemconfig(END, background="", foreground="#e74c3c")
            content_listbox.insert(END,f"{i['text']}")
            content_list.append(i)
        content_num.set(f"共{total_content}条,当前共{offset}条")
def get_new_content():
    if content_situation.get() and content_listbox is not None and content_listbox.winfo_exists():
        data=content_listbox.curselection()
        if data:
            sel=data[0]//2
            content_text.set(content_list[sel]["text"])
        else:
            content_text.set("")
    root.after(1000,get_new_content)
def double_button_new_song(event):
    sel = music_listbox.curselection()
    if sel:
        play_music()
def search_by_enter(event):
    search()
def add_song_by_double_1(event):
    add_song_from_search()
def double_button_del(event):
    del_music()
def auto_next():
    data=music_listbox.curselection()
    if not pygame.mixer.music.get_busy() and not play_mode.get() and data and auto_next_song:
        if len(music_list)-1==data[0]:
            music_listbox.selection_clear(0, END)
            music_listbox.selection_set(0)
        else:
            music_listbox.selection_clear(0, END)
            music_listbox.selection_set(data[0]+1)
        play_music()
    elif not pygame.mixer.music.get_busy() and play_mode.get() and data and auto_next_song:
        play_music()
    root.after(400,auto_next)

##窗口函数
def content_new_window():
    global content_listbox,content_window,offset
    offset=0
    if content_listbox is not None and content_listbox.winfo_exists():
        content_list.clear()
        content_listbox.delete(0, END)
    content_num.set(f"共{total_content}条,当前共{offset}条")

    content_window=Toplevel(root)
    content_window.title("content_window")

    content_listbox=Listbox(content_window,width=50)
    content_listbox.grid(row=0,column=0)
    Checkbutton(content_window,text="评论",variable=content_situation).grid(row=1,column=1)
    Button(content_window,text="more",height=1,width=5,command=see_more).grid(row=1,column=0)
    Label(content_window,textvariable=content_num).grid(row=2,column=0)
    Label(content_window,textvariable=content_text,font=("",10,""),width=50,wraplength=200,justify="left").grid(row=3,column=0)
def search_new_window():
    global search_listbox,input_keyword
    search_window=Toplevel(root)
    search_window.title("search_window")
    input_keyword=Entry(search_window)
    search_listbox=Listbox(search_window)
    cb=ttk.Combobox(search_window,textvariable=search_source_var,values=search_options,state="readonly")
    cb.grid(row=3,column=1)
    Label(search_window,textvariable=search_source_var).grid(row=3,column=0)
    search_listbox.grid(row=0,column=0,columnspan=2,sticky="ew")
    Label(search_window,text="keyword").grid(row=1,column=0)
    input_keyword.grid(row=1,column=1)
    Button(search_window,text="search",height=1,width=5,command=search).grid(row=2,column=0,sticky="ew")
    Button(search_window,text="add",height=1,width=5,command=add_song_from_search).grid(row=2,column=1,sticky="ew")
    input_keyword.bind("<Return>",search_by_enter)
    search_listbox.bind("<Double-Button-1>",add_song_by_double_1)
def desktop_lrc_window():
    global desktop_lrc
    if config_dict["desktop_lrc"]["situation"]:
        if desktop_lrc is None:
            desktop_lrc=Toplevel(root)
            desktop_lrc.overrideredirect(True)
            desktop_lrc.attributes('-topmost', True)
            desktop_lrc.config(bg="#FAEBD7")
            desktop_lrc.wm_attributes('-transparentcolor',"#FAEBD7")
            l=Label(desktop_lrc,textvariable=desktop_lrc_text,fg=config_dict["desktop_lrc"]["colour"],bg=config_dict["desktop_lrc"]["bg"],font=(config_dict["desktop_lrc"]["font_name"],config_dict["desktop_lrc"]["size"],""),wraplength=config_dict["desktop_lrc"]["wraplength"])
            l.pack()
            def move(event):
                desktop_lrc._first_x=event.x
                desktop_lrc._first_y=event.y
            def do_move(event):
                x=event.x_root-desktop_lrc._first_x
                y=event.y_root-desktop_lrc._first_y
                desktop_lrc.geometry(f"+{x}+{y}")
            l.bind("<B1-Motion>", do_move)
            l.bind("<Button-1>",move)
    root.after(200,desktop_lrc_window)
def add_song_new_window():
    global add_song_input
    add_song_window=Toplevel(root)
    add_song_input=Entry(add_song_window)
    add_song_window.title("add_song_new_window")
    Label(add_song_window,text="音乐id").grid(row=0,column=0)
    Button(add_song_window,text="添加",height=1,width=8,command=add_song).grid(row=1,column=0,columnspan=2)
    add_song_input.grid(row=0,column=1)
    Label(add_song_window,textvariable=add_song_source_var).grid(row=2,column=0)
    ttk.Combobox(add_song_window,textvariable=add_song_source_var,values=add_song_options,state="readonly").grid(row=2,column=1)

l1=Label(root,textvariable=time_get)
l2=Label(root,textvariable=now_play_music_trans_name,fg="red",font=("",10,""),width=50,wraplength=350)
b1=Button(root,text="播放",height=1,width=5,command=play_music)
b2=Button(root,text="停止",height=1,width=5,command=stop)
b3=Button(root,text="继续",height=1,width=5,command=unpause)
b4=Button(root,text="暂停",height=1,width=5,command=pause)
b5=Button(root,text="评论",height=1,width=5,command=content_new_window)
b6=Button(root,text="搜索",height=1,width=5,command=search_new_window)
b7=Button(root,text="add",height=1,width=5,command=add_song_new_window)
music_listbox=Listbox(root)
music_lrc_listbox=Listbox(root,width=50)
vol_scale=Scale(root,from_=0,to=100,orient="horizontal",resolution=1,length=150,label="音量",tickinterval=20,showvalue=True,sliderlength=20,command=change_vol)
cb1=Checkbutton(root,text="外语/中文字幕",variable=lrc_language)
cb2=Checkbutton(root,text="循环播放",variable=play_mode)

b1.grid(row=2,column=5,sticky="w")
b2.grid(row=3,column=5,sticky="w")
b3.grid(row=4,column=5,sticky="w")
b4.grid(row=5,column=5,sticky="w")
b5.grid(row=2,column=6,sticky="w")
b6.grid(row=3,column=6,sticky="w")
b7.grid(row=4,column=6,sticky="w")
l1.grid(row=6,column=5,sticky="w",columnspan=2)
l2.grid(row=6,column=2,sticky="w",columnspan=2)
music_listbox.grid(row=0,column=0,columnspan=2,rowspan=6,sticky="nse")
music_lrc_listbox.grid(row=0,column=2,columnspan=4,rowspan=6,sticky="w")
vol_scale.grid(row=6,column=0,columnspan=2,sticky="e")
cb1.grid(row=0,column=5,columnspan=2,sticky="w")
cb2.grid(row=1,column=5,columnspan=2,sticky="w")

##事件
music_listbox.bind("<Double-Button-1>",double_button_new_song)
music_listbox.bind("<Return>",double_button_new_song)
music_listbox.bind("<Double-Button-3>",double_button_del)


##函数
show_saved_music_list()
lrc_sync()
desktop_lrc_window()
get_new_time()
get_new_content()
auto_next()
##初始设定
now_play_music_trans_name.set(f"当前播放:无")
vol_scale.set(50)
change_vol("50")
atexit.register(clean_up_temp_file)
atexit.register(save_music_list)
##进主程序
root.mainloop()


'''
∧＿∧   
( ・ω・)＝つ≡つ
(っ ≡つ＝つ
/ )ババババ
(/￣∪]\
写代码要像诗(屎)一样,掉!
by_misaka10030/yang/bilibili/纯"古法编程"勿拷打
'''
