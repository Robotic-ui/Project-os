# Importing Required libraries & Modules
from tkinter import *
from tkinter import messagebox
from tkinter import filedialog

# Defining TextEditor Class
class TextEditor:
  # Defining Constructor
  def __init__(self,root):
    # Assigning root
    self.root = root
    # Title of the window
    self.root.title("EDIT")

    # Window Geometry
    self.root.geometry("1200x700+200+150")

    # Initializing filename
    self.filename = None

    # Undo stack: snapshots of text (previous states)
    self.undo_stack = []
    self._last_snapshot = ""
    self._suppress_undo = False

    # Declaring Title variable
    self.title = StringVar()

    # Declaring Status variable
    self.status = StringVar()

    # Creating Titlebar
    self.titlebar = Label(self.root,textvariable=self.title,font=("times new roman",15,"bold"),bd=2,relief=GROOVE)

    # Packing Titlebar to root window
    self.titlebar.pack(side=TOP,fill=BOTH)

    # Calling Settitle Function
    self.settitle()

    # Creating Statusbar
    self.statusbar = Label(self.root,textvariable=self.status,font=("times new roman",15,"bold"),bd=2,relief=GROOVE)

    # Packing status bar to root window
    self.statusbar.pack(side=BOTTOM,fill=BOTH)

    # Initializing Status
    self.status.set("Welcome To Cyber-EDIT")

    # Creating Menubar
    self.menubar = Menu(self.root,font=("times new roman",15,"bold"),activebackground="skyblue")

    # Configuring menubar on root window
    self.root.config(menu=self.menubar)

    # Creating File Menu
    self.filemenu = Menu(self.menubar,font=("times new roman",12,"bold"),activebackground="skyblue",tearoff=0)

    # Adding New file Command
    self.filemenu.add_command(label="New",accelerator="Ctrl+N",command=self.newfile)

    # Adding Open file Command
    self.filemenu.add_command(label="Open",accelerator="Ctrl+O",command=self.openfile)

    # Adding Save File Command
    self.filemenu.add_command(label="Save",accelerator="Ctrl+S",command=self.savefile)

    # Adding Save As file Command
    self.filemenu.add_command(label="Save As",accelerator="Ctrl+Shift+S",command=self.saveasfile)

    # Adding Separator
    self.filemenu.add_separator()

    # Adding Exit window Command
    self.filemenu.add_command(label="Exit",accelerator="Ctrl+E",command=self.exit)

    # Cascading filemenu to menubar
    self.menubar.add_cascade(label="File", menu=self.filemenu)

    # Creating Edit Menu
    self.editmenu = Menu(self.menubar,font=("times new roman",12,"bold"),activebackground="skyblue",tearoff=0)

    # Adding Cut text Command
    self.editmenu.add_command(label="Cut",accelerator="Ctrl+X",command=self.cut)

    # Adding Copy text Command
    self.editmenu.add_command(label="Copy",accelerator="Ctrl+C",command=self.copy)

    # Adding Paste text command
    self.editmenu.add_command(label="Paste",accelerator="Ctrl+V",command=self.paste)

    # Adding Separator
    self.editmenu.add_separator()

    # Adding Undo text Command
    self.editmenu.add_command(label="Undo",accelerator="Ctrl+Z",command=self.undo)

    # Cascading editmenu to menubar
    self.menubar.add_cascade(label="Edit", menu=self.editmenu)

    # Creating Help Menu
    self.helpmenu = Menu(self.menubar,font=("times new roman",12,"bold"),activebackground="skyblue",tearoff=0)

    # Adding About Command
    self.helpmenu.add_command(label="About",command=self.infoabout)

    # Cascading helpmenu to menubar
    self.menubar.add_cascade(label="Help", menu=self.helpmenu)

    # Creating Scrollbar
    scrol_y = Scrollbar(self.root,orient=VERTICAL)

    # Creating Text Area
    self.txtarea = Text(self.root,yscrollcommand=scrol_y.set,font=("times new roman",15,"bold"),state="normal",relief=GROOVE)

    # Packing scrollbar to root window
    scrol_y.pack(side=RIGHT,fill=Y)

    # Adding Scrollbar to text area
    scrol_y.config(command=self.txtarea.yview)

    # Packing Text Area to root window
    self.txtarea.pack(fill=BOTH,expand=1)

    # Calling shortcuts function
    self.shortcuts()

  # Defining settitle function
  def settitle(self):
    # Checking if Filename is not None
    if self.filename:
      # Updating Title as filename
      self.title.set(self.filename)
    else:
      # Updating Title as Untitled
      self.title.set("Untitled")

  # Defining New file Function
  def newfile(self,*args):
    # Clearing the Text Area
    self._suppress_undo = True
    self.txtarea.delete("1.0",END)
    self.txtarea.edit_modified(False)
    self._suppress_undo = False
    # Resetting undo stack
    self.undo_stack = []
    self._last_snapshot = ""
    # Updating filename as None
    self.filename = None
    # Calling settitle function
    self.settitle()
    # Updating status
    self.status.set("New File Created")

  # Defining Open File Function
  def openfile(self,*args):
    # Exception handling
    try:
      # Asking for file to open
      self.filename = filedialog.askopenfilename(title = "Select file",filetypes = (("All Files","*.*"),("Text Files","*.txt"),("Python Files","*.py")))
      # Checking if filename not none
      if self.filename:
        # Opening file in readmode
        infile = open(self.filename,"r")
        # Clearing text area
        self._suppress_undo = True
        self.txtarea.delete("1.0",END)
        # Inserting data line by line into text area
        for line in infile:
          self.txtarea.insert(END,line)
        # Closing the file
        infile.close()
        self.txtarea.edit_modified(False)
        self._suppress_undo = False
        # Resetting undo stack
        self.undo_stack = []
        self._last_snapshot = self.txtarea.get("1.0",END)
        # Calling Set title
        self.settitle()
        # Updating Status
        self.status.set("Opened Successfully")
    except Exception as e:
      messagebox.showerror("Exception",str(e))

  # Defining Save File Function
  def savefile(self,*args):
    # Exception handling
    try:
      # Checking if filename not none
      if self.filename:
        # Reading the data from text area
        data = self.txtarea.get("1.0",END)
        # Opening File in write mode
        outfile = open(self.filename,"w")
        # Writing Data into file
        outfile.write(data)
        # Closing File
        outfile.close()
        # Calling Set title
        self.settitle()
        # Updating Status
        self.status.set("Saved Successfully")
      else:
        self.saveasfile()
    except Exception as e:
      messagebox.showerror("Exception",str(e))

  # Defining Save As File Function
  def saveasfile(self,*args):
    # Exception handling
    try:
      # Asking for file name and type to save
      untitledfile = filedialog.asksaveasfilename(title = "Save file As",defaultextension=".txt",initialfile = "Untitled.txt",filetypes = (("All Files","*.*"),("Text Files","*.txt"),("Python Files","*.py")))
      # Checking if file dialog was cancelled
      if not untitledfile:
        return
      # Reading the data from text area
      data = self.txtarea.get("1.0",END)
      # Opening File in write mode
      outfile = open(untitledfile,"w")
      # Writing Data into file
      outfile.write(data)
      # Closing File
      outfile.close()
      # Updating filename as Untitled
      self.filename = untitledfile
      # Calling Set title
      self.settitle()
      # Updating Status
      self.status.set("Saved Successfully")
    except Exception as e:
      messagebox.showerror("Exception",str(e))

  # Defining Exit Function
  def exit(self,*args):
    op = messagebox.askyesno("WARNING","Your Unsaved Data May be Lost!!")
    if op>0:
      self.root.destroy()
    else:
      return

  # Defining Cut Function
  def cut(self,*args):
    self.txtarea.event_generate("<<Cut>>")

  # Defining Copy Function
  def copy(self,*args):
    self.txtarea.event_generate("<<Copy>>")

  # Defining Paste Function
  def paste(self,*args):
    self.txtarea.event_generate("<<Paste>>")

  # Defining Undo Function (real undo via snapshot stack)
  def undo(self,*args):
    if self.undo_stack:
      prev = self.undo_stack.pop()
      self._suppress_undo = True
      self.txtarea.delete("1.0",END)
      self.txtarea.insert("1.0",prev)
      self.txtarea.edit_modified(False)
      self._suppress_undo = False
      self._last_snapshot = prev
      self.status.set("Undone")
    else:
      self.status.set("Nothing to Undo")

  # Defining _on_modified helper for undo stack
  def _on_modified(self,event=None):
    if self._suppress_undo:
      return
    cur = self.txtarea.get("1.0",END)
    if cur != self._last_snapshot:
      self.undo_stack.append(self._last_snapshot)
      self._last_snapshot = cur

  # Defining About Function
  def infoabout(self):
    messagebox.showinfo("About Text Editor","EDITOR is a simple text editor included with the OS")

  # Defining shortcuts Function
  def shortcuts(self):
    # Binding Ctrl+n to newfile function
    self.txtarea.bind("<Control-n>",self.newfile)
    # Binding Ctrl+o to openfile function
    self.txtarea.bind("<Control-o>",self.openfile)
    # Binding Ctrl+s to savefile function
    self.txtarea.bind("<Control-s>",self.savefile)
    # Binding Ctrl+Shift+s to saveasfile function
    self.txtarea.bind("<Control-Shift-s>",self.saveasfile)
    # Binding Ctrl+e to exit function
    self.txtarea.bind("<Control-e>",self.exit)
    # Binding Ctrl+x to cut function
    self.txtarea.bind("<Control-x>",self.cut)
    # Binding Ctrl+c to copy function
    self.txtarea.bind("<Control-c>",self.copy)
    # Binding Ctrl+v to paste function
    self.txtarea.bind("<Control-v>",self.paste)
    # Binding Ctrl+z to undo function
    self.txtarea.bind("<Control-z>",self.undo)
    # Track modifications for the undo stack
    self.txtarea.bind("<<Modified>>",self._on_modified)

# Creating TK Container, calling all functions
root = Tk()
TextEditor(root)
root.mainloop()
