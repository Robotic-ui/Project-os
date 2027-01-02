from tkinter import *
from tkinter import messagebox
from tkinter import filedialog
from tkinter import ttk
import os

class FileExplorer:
  def __init__(self,root):
    self.root = root
    self.root.title("File Explorer")
    self.root.geometry("500x500")

    # Drive selection
    self.drivevar = StringVar()
    self.drives = [l + ":" for l in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" if os.path.exists(l + ":")]
    if not self.drives:
      self.drives = ["/"]
    self.drivevar.set(self.drives[0])

    top = Frame(self.root)
    top.pack(fill=X,padx=5,pady=5)

    Label(top,text="Drive:").pack(side=LEFT)
    self.drivebox = ttk.Combobox(top,textvariable=self.drivevar,values=self.drives,state="readonly",width=8)
    self.drivebox.pack(side=LEFT,padx=5)
    self.drivebox.bind("<<ComboboxSelected>>",lambda e: self.navigate(self.drivevar.get()))

    self.upbutton = Button(top,text="Up",command=self.go_up)
    self.upbutton.pack(side=RIGHT)
    self.backbutton = Button(top,text="Back",command=self.go_back)
    self.backbutton.pack(side=RIGHT,padx=5)

    # Current path label
    self.pathvar = StringVar()
    self.pathlabel = Label(self.root,textvariable=self.pathvar,relief=SUNKEN,anchor=W,padx=5)
    self.pathlabel.pack(fill=X,padx=5,pady=2)

    # Listbox of files/dirs
    self.listbox = Listbox(self.root,relief=GROOVE,font=("times new roman",12,"bold"))
    self.listbox.pack(fill=BOTH,expand=1,padx=5,pady=5)
    self.listbox.bind("<Double-Button-1>",self.on_double_click)

    self.history = []
    self.current = None
    self.navigate(self.drives[0])

  def navigate(self,path):
    if self.current is not None and self.current != path:
      self.history.append(self.current)
    self.current = path
    self._refresh(path)

  def _refresh(self,path):
    self.pathvar.set(path)
    self.drivevar.set(path)
    self.listbox.delete(0,END)
    try:
      entries = os.listdir(path)
    except OSError:
      entries = []
    dirs = sorted([e for e in entries if os.path.isdir(os.path.join(path,e))])
    files = sorted([e for e in entries if not os.path.isdir(os.path.join(path,e))])
    for d in dirs:
      self.listbox.insert(END,"[DIR]  " + d)
    for f in files:
      self.listbox.insert(END,"[FILE] " + f)

  def go_up(self):
    norm = os.path.normpath(self.current)
    parent = os.path.dirname(norm)
    if parent and parent != self.current:
      self.navigate(parent)

  def go_back(self):
    if self.history:
      prev = self.history.pop()
      self.current = prev
      self._refresh(prev)

  def on_double_click(self,event):
    idx = self.listbox.curselection()
    if not idx:
      return
    raw = self.listbox.get(idx[0])
    name = raw.split("  ",1)[1] if "  " in raw else raw
    full = os.path.join(self.current,name)
    if os.path.isdir(full):
      self.navigate(full)
    else:
      try:
        os.startfile(full)
      except Exception as e:
        messagebox.showerror("Error",str(e))

root = Tk()
FileExplorer(root)
root.mainloop()
