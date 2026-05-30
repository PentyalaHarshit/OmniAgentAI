from tools.filesystem_tool import FileSystemTool
class FilesystemMCP:
    def __init__(self): self.fs=FileSystemTool()
    def write(self, filename, content): return self.fs.write_file(filename, content)
    def read(self, filename): return self.fs.read_file(filename)
