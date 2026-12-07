from scapy.all import *
from scapy.layers.bluetooth4LE import BTLE



packets = rdpcap("/home/garba-john-ashifa/Downloads/capture-8.pcap")

fragments = { }


for packet in packets:
   if BTLE not in packet or packet[BTLE].access_addr != 0xE95FA455:
     continue

   if not packet.haslayer("ATT_Handle_Value_Notification"):
    continue

   notif = packet.getlayer("ATT_Handle_Value_Notification")
   if getattr(notif, "gatt_handle",  None)!= 0x0030:
    continue


   data = bytes(notif.value)
   if len(data) < 2:
    continue

   sequence = int.from_bytes(data[:2], "little")
   text = data[ 2: ].decode("ascii", errors="replace")

   if sequence not  in fragments:
      fragments[sequence]= text


#reconstructing the log and print it to show the flag
log = ""
for sequence in sorted(fragments):
  log = log + fragments[sequence]

print("Reconstructed the Log")
print(log)


