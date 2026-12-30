# ============================================================
#  Contrôleur SDN POX — Switch à apprentissage + Pare-feu
#  Bloque la communication entre certaines paires d'hôtes.
#  Lancement :  python3 pox.py firewall
# ============================================================
from pox.core import core
import pox.openflow.libopenflow_01 as of

log = core.getLogger()

# Paires d'hôtes interdites de communiquer (dans les 2 sens)
BLOQUES = [("10.0.0.1", "10.0.0.4")]

def _bloque(a, b):
    return (str(a), str(b)) in BLOQUES or (str(b), str(a)) in BLOQUES

class SwitchPareFeu(object):
    def __init__(self, connection):
        self.connection = connection
        self.mac_to_port = {}
        connection.addListeners(self)

    def _handle_PacketIn(self, event):
        packet = event.parsed
        if not packet.parsed:
            return
        in_port = event.port
        self.mac_to_port[packet.src] = in_port

        # --- Règle pare-feu : bloquer les paires IP interdites ---
        ip = packet.find('ipv4')
        if ip is not None and _bloque(ip.srcip, ip.dstip):
            msg = of.ofp_flow_mod()
            msg.match.dl_type = 0x0800          # IPv4
            msg.match.nw_src = ip.srcip
            msg.match.nw_dst = ip.dstip
            msg.idle_timeout = 30
            msg.hard_timeout = 60
            self.connection.send(msg)           # aucune action = DROP
            log.info("PARE-FEU: bloque %s -> %s", ip.srcip, ip.dstip)
            return

        # --- Sinon : comportement switch à apprentissage ---
        if packet.dst in self.mac_to_port:
            out_port = self.mac_to_port[packet.dst]
            msg = of.ofp_flow_mod()
            msg.match = of.ofp_match.from_packet(packet, in_port)
            msg.idle_timeout = 10
            msg.hard_timeout = 30
            msg.actions.append(of.ofp_action_output(port=out_port))
            msg.data = event.ofp
            self.connection.send(msg)
        else:
            msg = of.ofp_packet_out()           # destination inconnue -> inondation
            msg.data = event.ofp
            msg.actions.append(of.ofp_action_output(port=of.OFPP_FLOOD))
            self.connection.send(msg)

def launch():
    def start_switch(event):
        SwitchPareFeu(event.connection)
    core.openflow.addListenerByName("ConnectionUp", start_switch)
    log.info("Pare-feu SDN charge (h1 <-> h4 bloques)")
