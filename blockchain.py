from dataclasses import dataclass #transaction data
import dataclasses
from collections import deque # memory-pool
import time #time stamp
import secrets # private key
import ecdsa #public key
from typing import List #force structure layout for an empty list
import hashlib
import threading # multiple mining instances
@dataclass
class ndata:
    aor: str = None
    TA: int = None

@dataclass
class transaction:
    tx_id: str 

    @dataclass
    class INPUT:
        tx_id: str
        vout: int
        scriptsig: str
    @dataclass
    class OUTPUT:
        amt: int
        scriptpubkey: str

    inputs: List[INPUT]
    outputs: List[OUTPUT]

@dataclass
class UTXO:
    tx_id: str #referencing previous transaction
    vout : int    
    output: transaction.OUTPUT 

class User():
    user_counter = 0
    def __init__(self):
        User.user_counter +=1

        self.id = f"User-{User.user_counter}"
        pk = hashlib.sha256(secrets.token_bytes(32)).digest()
        self.private_key = pk.hex()
        vk = ecdsa.SigningKey.from_string(pk, curve=ecdsa.SECP256k1).verifying_key
        self.public_key = vk.to_string(encoding="compressed").hex()

        self.wallet = wallet(self.public_key,self.private_key)
        self.miner = Miner(self.public_key,self.id)

class Miner():
    def __init__(self,pub_key,name):
        self.name = name
        self.public_key = pub_key

    def mine(self):
        # Validate in mempool order so a child can use a valid parent's change.
        working_utxos = dict(utxoset.globalUTXOset)
        MAX_SIZE = 3000
        c_size = 0
        confirm_trans = []
        invalid_trans = []
        for t in list(pool.queue):
            input_keys = [f"{i.tx_id}:{i.vout}" for i in t.inputs]
            if len(set(input_keys)) != len(input_keys) or any(key not in working_utxos for key in input_keys):
                invalid_trans.append(t)
                continue
            input_utxos = [working_utxos[key] for key in input_keys]
            if sum(u.output.amt for u in input_utxos) < sum(o.amt for o in t.outputs):
                invalid_trans.append(t)
                continue

            valid = True
            for focus_index, focus in enumerate(t.inputs):
                try:
                    signature_hex, pubkey_hex = focus.scriptsig.split(":")
                    raw = str(len(t.inputs))
                    for index, other in enumerate(t.inputs):
                        previous_script = input_utxos[index].output.scriptpubkey if index == focus_index else ""
                        raw += other.tx_id + str(other.vout) + previous_script
                    raw += str(len(t.outputs))
                    for output in t.outputs:
                        raw += str(output.amt) + output.scriptpubkey
                    digest = hashlib.sha256(raw.encode()).digest()
                    previous_script = input_utxos[focus_index].output.scriptpubkey
                    expected_key_hash = previous_script.split()[2]
                    if hashlib.sha256(pubkey_hex.encode()).hexdigest() != expected_key_hash:
                        valid = False
                        break
                    vk = ecdsa.VerifyingKey.from_string(bytes.fromhex(pubkey_hex), curve=ecdsa.SECP256k1)
                    vk.verify(bytes.fromhex(signature_hex), digest)
                except (ValueError, IndexError, ecdsa.BadSignatureError):
                    valid = False
                    break
            if not valid:
                invalid_trans.append(t)
                continue

            size = len(str(t.inputs)+str(t.outputs)) 
            if c_size + size > MAX_SIZE:
                continue
            confirm_trans.append(t)
            c_size += size
            for key in input_keys:
                del working_utxos[key]
            for vout, output in enumerate(t.outputs):
                working_utxos[f"{t.tx_id}:{vout}"] = UTXO(t.tx_id, vout, output)

        for t in invalid_trans:
            if t in pool.queue:
                pool.queue.remove(t)
        pool.rebuild_pending()

        if confirm_trans:
            c = blockchain.head 
            while c.next is not None:
                c = c.next
            candidate = Node(c.block_ad,blockchain.network_difficulty)
            tx_input = [transaction.INPUT(tx_id = "" , vout = None , scriptsig = "")]
            tx_output = [transaction.OUTPUT(amt = blockchain.miner_reward ,scriptpubkey = f"OP_DUP OP_HASH160 {hashlib.sha256(self.public_key.encode()).hexdigest()} OP_EQUALVERIFY OP_CHECKSIG")]

            raw_str = str(len(tx_input))
            raw_str += (tx_input[0].tx_id + str(tx_input[0].vout) + tx_input[0].scriptsig + str(len(tx_output)) + str(tx_output[0].amt) + tx_output[0].scriptpubkey)
            candidate.add_TA(transaction(tx_id = hashlib.sha256(raw_str.encode()).hexdigest() , inputs = tx_input, outputs = tx_output))
            for t in confirm_trans:
                candidate.add_TA(t)
        else:
            print("No transactions found")
            return
        candidate.block_hash()
        if candidate.block_ad == "INITIALISED":
            return
        print(f"Winner{self.name}")
        if candidate.timestamp > blockchain.timecheck() and candidate.timestamp < time.time() + 7200 :
            blockchain.append(candidate)
        else:
            print("error: mining failed")
            return

        for t in confirm_trans:
            if t in pool.queue:
                pool.queue.remove(t)
        # Apply in block order: a child may spend an output created by its parent
        # earlier in this same block.
        confirmed_view = dict(utxoset.globalUTXOset)
        for t in candidate.TD:
            if not (len(t.inputs) == 1 and t.inputs[0].tx_id == "" and t.inputs[0].vout is None):
                for item in t.inputs:
                    confirmed_view.pop(f"{item.tx_id}:{item.vout}", None)
            for index, output in enumerate(t.outputs):
                key = f"{t.tx_id}:{index}"
                confirmed_view[key] = UTXO(t.tx_id, index, output)
        utxoset.globalUTXOset.clear()
        utxoset.globalUTXOset.update(confirmed_view)
        pool.rebuild_pending()

        print(candidate.block_ad)



class wallet():
    def __init__(self,public_key,private_key):
        self.pub_key = public_key
        self.priv_key = private_key
        self.initial_walletcapture = False
        self.bal : List[UTXO] = []

    def tx(self,ndata):
        if not isinstance(ndata.TA, int) or ndata.TA <= 0:
            print("INVALID AMOUNT!")
            return None

        owner_hash = hashlib.sha256(self.pub_key.encode()).hexdigest()
        candidates = {}
        reserved = pool.reserved_inputs
        for item in self.bal:
            key = f"{item.tx_id}:{item.vout}"
            confirmed = utxoset.globalUTXOset.get(key)
            if confirmed and key not in reserved and owner_hash in confirmed.output.scriptpubkey:
                candidates[key] = confirmed
        for key, item in pool.pending_utxos.items():
            if key not in reserved and owner_hash in item.output.scriptpubkey:
                candidates[key] = item

        # Prefer confirmed funds; pending change is only selected if needed.
        confirmed = [u for k, u in candidates.items() if k in utxoset.globalUTXOset]
        pending = [u for k, u in candidates.items() if k not in utxoset.globalUTXOset]
        selected = []
        total = 0
        for item in sorted(confirmed, key=lambda u: u.output.amt, reverse=True) + sorted(pending, key=lambda u: u.output.amt, reverse=True):
            selected.append(item)
            total += item.output.amt
            if total >= ndata.TA:
                break
        if total < ndata.TA:
            print("INSUFFICIENT BALANCE!")
            return None

        tx_inputs = [transaction.INPUT(item.tx_id, item.vout, "") for item in selected]
        recipient_script = f"OP_DUP OP_HASH160 {hashlib.sha256(ndata.aor.encode()).hexdigest()} OP_EQUALVERIFY OP_CHECKSIG"
        tx_outputs = [transaction.OUTPUT(ndata.TA, recipient_script)]
        if total > ndata.TA:
            change_script = f"OP_DUP OP_HASH160 {owner_hash} OP_EQUALVERIFY OP_CHECKSIG"
            tx_outputs.append(transaction.OUTPUT(total - ndata.TA, change_script))

        sk = ecdsa.SigningKey.from_string(bytes.fromhex(self.priv_key), curve=ecdsa.SECP256k1)
        for focus, item in enumerate(selected):
            raw = str(len(tx_inputs))
            for index, tx_input in enumerate(tx_inputs):
                script = item.output.scriptpubkey if index == focus else ""
                raw += tx_input.tx_id + str(tx_input.vout) + script
            raw += str(len(tx_outputs))
            for output in tx_outputs:
                raw += str(output.amt) + output.scriptpubkey
            signature = sk.sign_deterministic(hashlib.sha256(raw.encode()).digest())
            tx_inputs[focus].scriptsig = f"{signature.hex()}:{self.pub_key}"

        raw_id = str(len(tx_inputs))
        for tx_input in tx_inputs:
            raw_id += tx_input.tx_id + str(tx_input.vout) + tx_input.scriptsig
        raw_id += str(len(tx_outputs))
        for output in tx_outputs:
            raw_id += str(output.amt) + output.scriptpubkey
        trans = transaction(hashlib.sha256(raw_id.encode()).hexdigest(), tx_inputs, tx_outputs)
        if pool.add_to_mempool(trans):
            return trans
        print("INPUT ALREADY RESERVED!")
        return None

    def update_wal_bal(self):
        target_key = hashlib.sha256(self.pub_key.encode()).hexdigest()
        # Rebuild from the authoritative confirmed set so spent outputs and
        # duplicate wallet entries cannot survive a refresh.
        self.bal = [item for item in utxoset.globalUTXOset.values()
                    if target_key in item.output.scriptpubkey]
        self.initial_walletcapture = True

        
class UTXOset:
    def __init__(self):
        self.globalUTXOset = {}

    def add_UTXO(self,outputUTXO):
        key = f"{outputUTXO.tx_id}:{outputUTXO.vout}"
        self.globalUTXOset[key] = outputUTXO

class mempool():
    def __init__(self):
        self.queue = []
        self.pending_utxos = {}
        self.reserved_inputs = set()

    def rebuild_pending(self):
        """Recreate pending outputs and input reservations from queue order."""
        self.pending_utxos = {}
        self.reserved_inputs = set()
        for tx in self.queue:
            input_keys = [f"{item.tx_id}:{item.vout}" for item in tx.inputs]
            if len(set(input_keys)) != len(input_keys):
                continue
            if any(key in self.reserved_inputs for key in input_keys):
                continue
            if any(key not in utxoset.globalUTXOset and key not in self.pending_utxos for key in input_keys):
                continue
            self.reserved_inputs.update(input_keys)
            for index, output in enumerate(tx.outputs):
                key = f"{tx.tx_id}:{index}"
                self.pending_utxos[key] = UTXO(tx.tx_id, index, output)
        
    def add_to_mempool(self,transaction):
        input_keys = [f"{item.tx_id}:{item.vout}" for item in transaction.inputs]
        if len(set(input_keys)) != len(input_keys) or any(key in self.reserved_inputs for key in input_keys):
            return False
        if any(key not in utxoset.globalUTXOset and key not in self.pending_utxos for key in input_keys):
            return False
        self.queue.append(transaction)
        self.rebuild_pending()
        return True

    def pop_from_mempool(self,transaction = None):
        result = self.queue.remove(transaction)
        self.rebuild_pending()
        return result
        
class Node():
    def __init__(self,parent_ad=None,difficulty =None):
        self.TD = []
        #self.MAX_BLOCK_SIZE = 3000
        self.difficulty = difficulty
        self.parent_ad=parent_ad
        self.timestamp=time.time()
        self.winning_nonce = 0
        self.block_ad = "INITIALISED"
        self.next = None

    def add_TA(self, transaction):
        self.TD.append(transaction)

    def merkel_root(self):
        t = [tx.tx_id for tx in self.TD]
        
        if not t:
            return hashlib.sha256(("").encode()).hexdigest()

        temp =[]
        while_loop_check = False
        while len(t)!=1:
            while_loop_check = True
            for i in range(0,len(t),2):
                if i == len(t) - 1:
                    temp.append(hashlib.sha256((t[i]+t[i]).encode()).hexdigest())
                else:
                    temp.append(hashlib.sha256((t[i]+t[i+1]).encode()).hexdigest())
            t = temp
            temp =[]
        if len(t) == 1 and while_loop_check is False:
            return t[0]
        return t[0]

    def block_hash(self):
        
        nonce = 0
        cache_merkle = self.merkel_root()
        base_timestamp = str(self.timestamp)
        network_diff = int(self.difficulty,16)
        while True:
            if not blockchain.network_race_active:
                return None
            if nonce > 0 and nonce % 2000 == 0:
                self.timestamp = time.time()
                base_timestamp = str(self.timestamp)

            raw = self.parent_ad + cache_merkle + base_timestamp + self.difficulty + str(nonce)
            blockhead = hashlib.sha256(raw.encode()).hexdigest()

            if int(blockhead,16) < network_diff:
                blockchain.network_race_active = False
                self.winning_nonce = nonce
                self.timestamp = time.time()
                self.block_ad = blockhead
                return 
            else:
                nonce +=1   
                      

class Linkedlist():
    def __init__(self):
        self.head = gen0
        self.block_count = 1
        self.network_difficulty = "0000ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff" #why this starting difficulty?
        self.miner_reward = 30 
        self.network_race_active = True

    def append(self,NODE):
        self.block_count += 1

        if self.block_count% 10 == 0:
            difficulty_num = int(self.network_difficulty, 16)
            difficulty_num = int(difficulty_num * (NODE.winning_nonce / 65536))
            self.network_difficulty = f"{difficulty_num:064x}"
        if self.block_count % 500 == 0:
            c = self.miner_reward / 2
            self.miner_reward = c
        c = self.head
        while c.next is not None:
            c = c.next
        c.next = NODE

    def timecheck(self):
        a=[]
        if self.block_count < 11:
            c = self.head
            while c is not None:
                a.append(c.timestamp)
                c=c.next
            a.sort()
            if len(a) % 2 != 0:
                return a[((self.block_count + 2 - 1) // 2) - 1] # ceiling division formula (a+b-1 // b)
            else:

                return ((a[self.block_count//2 -1] + a[self.block_count//2])/2)
        else:
            skipped_blocks = self.block_count - 11
            c = self.head
            for _ in range(skipped_blocks):
                c = c.next
        
            while c is not None:
                a.append(c.timestamp)
                c=c.next
            a.sort()
            if len(a) % 2 != 0:
                return a[((11 + 2 - 1) // 2) - 1] # ceiling division formula (a+b-1 // b)
            else:
                return ((a[11//2 -1] + a[11//2])/2)

gen0 = Node("0"*64,"0000ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff")
###############################
blockchain = Linkedlist()
pool = mempool()
utxoset = UTXOset()

#genesis initlisation

'''''
blockchain.network_race_active = True
thread1 = threading.Thread(target=A.miner.mine)
thread2 = threading.Thread(target=C.miner.mine)

thread1.start()
thread2.start()

thread1.join()
thread2.join()

A.wallet.update_wal_bal()
B.wallet.update_wal_bal()
C.wallet.update_wal_bal()

balance = 0
for r in C.wallet.bal:
    balance+= r.output.amt
print(balance)
'''''




             





