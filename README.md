# 🧠 Réseau SDN piloté par contrôleur — Mininet + POX (OpenFlow)

> Projet pratique réalisé en laboratoire (**VM Ubuntu 24.04**) dans le cadre du **Master 2 Télécommunications et Multimédia — ESMT Dakar**.
> Mise en place d'un **réseau programmable (SDN)** : un **contrôleur central** pilote des switches OpenFlow, puis application d'une **politique de sécurité** (pare-feu) décidée en logiciel.

---

## 🎯 Objectif

Démontrer concrètement le principe du **Software-Defined Networking** :

1. **Séparer** le plan de contrôle (le "cerveau", logiciel) du plan de données (les switches "exécutants").
2. Faire **piloter des switches par un contrôleur** via le protocole **OpenFlow**.
3. Observer l'**installation dynamique des flux** dans les switches.
4. Écrire son **propre contrôleur** appliquant une politique réseau (**pare-feu SDN**).

---

## 🧩 Concepts & outils

| Élément | Rôle |
|---------|------|
| **SDN** | Réseau où un logiciel central décide du comportement des équipements |
| **OpenFlow** | Protocole entre le contrôleur et les switches |
| **Mininet** | Émulateur : crée switches OpenFlow (Open vSwitch) + hôtes virtuels |
| **Open vSwitch (OVS)** | Switch logiciel (le plan de données) |
| **POX** | Contrôleur SDN écrit en Python (le plan de contrôle) |

> 💡 **Choix du contrôleur** : Ryu étant **non maintenu** et incompatible avec Python 3.12 / PEP 668 d'Ubuntu 24.04, le projet utilise **POX** (auto-contenu, fiable, mêmes concepts OpenFlow).

---

## 🏗️ Topologie

```
                        ┌───────────────┐
                        │  Contrôleur   │   POX  (plan de contrôle)
                        │   POX / 6633  │
                        └───────┬───────┘
                      OpenFlow  │  (N-South)
                   ┌────────────┼────────────┐
                 ┌─┴─┐        ┌─┴─┐        ┌─┴─┐
                 │ s1│────────│   │        │   │   switches OVS
                 └─┬─┘        └─┬─┘        └─┬─┘   (plan de données)
            ┌──────┴──────┐  s2 │          s3 │
          (arbre tree, depth=2, fanout=2)
        h1   h2                  h3   h4   (hôtes 10.0.0.1 → 10.0.0.4)
```

Topologie Mininet : `--topo tree,depth=2,fanout=2` → **3 switches + 4 hôtes**, tous pilotés par POX en **OpenFlow 1.0**.

---

## ⚙️ Mise en œuvre

### 1. Installation (Ubuntu 24.04)
```bash
sudo apt update
sudo apt install -y mininet openvswitch-switch
cd ~ && git clone https://github.com/noxrepo/pox   # branche 'gar' = Python 3
```

### 2. Lancer le contrôleur (terminal 1)
```bash
cd ~/pox
python3 pox.py forwarding.l2_learning      # switch L2 de base
```

### 3. Lancer le réseau (terminal 2)
```bash
sudo mn --controller=remote,ip=127.0.0.1,port=6633 \
        --topo tree,depth=2,fanout=2 --switch ovsk,protocols=OpenFlow10
mininet> pingall
```

---

## ✅ Résultats

| Étape | Preuve |
|-------|--------|
| Mininet opérationnel | `pingall` → **0% dropped** |
| **Switches pilotés par le contrôleur** | POX : `[00-00-00-00-00-0X] connected` (les 3 switches) |
| **Connectivité via le contrôleur** | `pingall` → **12/12** à travers les flux installés par POX |
| **Flux OpenFlow installés** | `dpctl dump-flows` montre les règles poussées par le contrôleur (`nw_src/nw_dst → actions=output:port`) |
| **Pare-feu SDN** | politique `h1 ↔ h4 bloqués` → `pingall` = **h1→h4 X, h4→h1 X**, tout le reste ✅ |

---

## 🔥 Le contrôleur personnalisé — pare-feu SDN

Le fichier [`controleur/firewall.py`](controleur/firewall.py) est un contrôleur POX qui :
- se comporte comme un **switch à apprentissage** (apprend MAC → port, installe les flux) ;
- **bloque** la communication entre des paires d'hôtes définies en Python (ici `10.0.0.1 ↔ 10.0.0.4`) en installant un **flux DROP** (flow_mod sans action).

**Lancement :**
```bash
cp firewall.py ~/pox/ext/
cd ~/pox && python3 pox.py firewall
```
**Extrait clé :**
```python
ip = packet.find('ipv4')
if ip is not None and _bloque(ip.srcip, ip.dstip):
    msg = of.ofp_flow_mod()
    msg.match.dl_type = 0x0800
    msg.match.nw_src = ip.srcip
    msg.match.nw_dst = ip.dstip
    self.connection.send(msg)      # aucune action = DROP
```

**Résultat :**
```
h1 -> h2 h3 X          h4 -> X h2 h3
*** Results: 16% dropped (2 pings bloqués : h1<->h4)
```

---

## 📸 Captures

Voir [`captures/`](captures/) : test Mininet, switches connectés au contrôleur POX, `pingall` via contrôleur, **flux OpenFlow installés**, et le **pare-feu SDN** isolant h1 ↔ h4.

---

## 🧠 Bilan & compétences

Ce projet démontre la maîtrise des fondamentaux du **SDN** : séparation plan de contrôle / plan de données, pilotage de switches par **OpenFlow**, installation dynamique de flux, et surtout la **programmabilité du réseau** — une politique de sécurité (pare-feu) écrite en quelques lignes de Python et appliquée de façon centralisée à tout le réseau. C'est le socle des architectures modernes **SDN / NFV** et des réseaux d'opérateurs programmables.

---

*Ibrahim YOUSSOUF — Master 2 Télécommunications & Multimédia, ESMT Dakar*
