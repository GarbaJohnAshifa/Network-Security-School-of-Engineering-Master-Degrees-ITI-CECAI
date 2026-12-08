from pathlib import Path
import subprocess

# tcp streams identified for the admin PC.
streams= "{17,18,29,30,62,75,83,84,89,107,118,123,127,136,140,142,147,157,173,200,210,220,221,223,262}"

output = subprocess.check_output(
    ["tshark", "-r", "/capture-8.pcap", "-Y", f"http.request && tcp.stream in {streams}", 
      "-T", "fields", "-e", "http.request.line"],
     text=True)

pieces= { }

# reading the x-trace headers and separate each  number from it fragment
for line in output.splitlines():
      for part in line.split(","):
         if part.strip().lower().startswith("x-trace:"):
               number, fragment = part.split(":", 1)[1].strip().split("-", 1)
               pieces[int(number)] = fragment.replace(r"\r", "").replace(r"\n", " ").strip()


##join the fragments, in order
print("netsec{" + "".join(pieces[i] for i in sorted(pieces)) + "}")