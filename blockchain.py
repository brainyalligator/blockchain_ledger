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
    def __init__(self,name = "User"):
        pk = hashlib.sha256(secrets.token_bytes(32)).digest()
        self.private_key = pk.hex()
        vk = ecdsa.SigningKey.from_string(pk, curve=ecdsa.SECP256k1).verifying_key
        self.public_key = vk.to_string(encoding="compressed").hex()

        self.wallet = wallet(self.public_key,self.private_key)
        self.miner = Miner(self.public_key,name)

class Miner():
    def __init__(self,pub_key,name):
        self.name = name
        self.public_key = pub_key

    def mine(self):
        invalid_trans = []
        for t in pool.queue:
            skip_outer =False
            for i in t.inputs: #cond 1
                if f"{i.tx_id}:{i.vout}" in utxoset.globalUTXOset:
                    continue
                else:
                    skip_outer = True
                    invalid_trans.append(t)
                    break
            if skip_outer:
                continue

            sum_inputs = 0 #cond 2
            sum_outputs = 0
            for i in t.inputs:
                sum_inputs += utxoset.globalUTXOset[f"{i.tx_id}:{i.vout}"].output.amt
            for i in t.outputs:
                sum_outputs +=i.amt

            if sum_inputs >= sum_outputs:
                continue
            else:
                invalid_trans.append(t)

        for t in invalid_trans:
            pool.queue.remove(t)


        ##########################
        invalid_trans = [] #cond 3 verification
        for t in pool.queue:
        
            for focus_index,focus in enumerate(t.inputs):
                check = True
                raw_trans_str =str(len(t.inputs))
                for j,i in enumerate(t.inputs):
                    if j == focus_index:
                        raw_trans_str += (i.tx_id + str(i.vout) + utxoset.globalUTXOset[f"{i.tx_id}:{i.vout}"].output.scriptpubkey)
                    else:
                        raw_trans_str += (i.tx_id + str(i.vout) + "")

                raw_trans_str += str(len(t.outputs))
                for o in t.outputs:
                    raw_trans_str += (str(o.amt)+o.scriptpubkey)

                recreated_trans_hash = hashlib.sha256(raw_trans_str.encode()).digest() #recreated raw transactional data

                focus_scriptsig = focus.scriptsig

                if ":" not in focus_scriptsig:
                    invalid_trans.append(t)
                    break

                signature_hex , pubkey_hex = focus.scriptsig.split(":") #unpacking signature and sender public key

                opcodes = utxoset.globalUTXOset[f"{focus.tx_id}:{focus.vout}"].output.scriptpubkey.split()

                stack = []
                stack.append(signature_hex)
                stack.append(pubkey_hex)

                for op in opcodes: #verifying if sender actually owns the receipts
                    if op == "OP_DUP":
                        top = stack[-1]
                        stack.append(top)
                    elif op == "OP_HASH160":
                        item = stack.pop()
                        stack.append(hashlib.sha256(item.encode()).hexdigest())

                    elif op == "OP_EQUALVERIFY":
                        targethash = stack.pop()
                        calchash = stack.pop()

                        if targethash != calchash:
                            check = False
                            break
                    elif op == "OP_CHECKSIG":
                        pubkey_test = stack.pop()
                        sig_test = stack.pop()

                        try:
                            vk = ecdsa.VerifyingKey.from_string(bytes.fromhex(pubkey_test), curve=ecdsa.SECP256k1)
                            vk.verify(bytes.fromhex(sig_test), recreated_trans_hash)
                            stack.append(True)

                        except ecdsa.BadSignatureError:
                            stack.append(False)
                            check = False
                            break
                    else:
                        stack.append(op)

                if not check or len(stack) == 0 or stack[-1] is not True:
                    invalid_trans.append(t)
                    break

        for t in invalid_trans:
            pool.queue.remove(t) 
        ###########################

        #cond 4 high transaction fee , change/size
    
        for t in pool.queue:
            sum_inputs = 0 
            sum_outputs = 0
            for i in t.inputs:
                sum_inputs += utxoset.globalUTXOset[f"{i.tx_id}:{i.vout}"].output.amt
            for i in t.outputs:
                sum_outputs +=i.amt

            t.fee_rate = (sum_inputs - sum_outputs)/len(str(t.inputs)+str(t.outputs))

        temp = sorted(pool.queue ,key = lambda tx: tx.fee_rate , reverse = True)

        MAX_SIZE = 3000
        c_size = 0
        confirm_trans = []
        for t in temp:

            size = len(str(t.inputs)+str(t.outputs)) 
        
            if c_size + size <= MAX_SIZE:
                confirm_trans.append(t)
                c_size += size
            else:
                continue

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

        for t in confirm_trans: #removing confirmed trans from mem pool
            pool.pop_from_mempool(t)

        for t in confirm_trans: #removing input receipts from global UTXO set
            for i in t.inputs:
                del utxoset.globalUTXOset[f"{i.tx_id}:{i.vout}"]

        for t in candidate.TD: #adding newly generated outputs to global UTXO set
            for index,o in enumerate(t.outputs):
                utxoset.add_UTXO(UTXO(tx_id = t.tx_id , vout = index , output = o))

        print(candidate.block_ad)



class wallet():
    def __init__(self,public_key,private_key):
        self.pub_key = public_key
        self.priv_key = private_key
        self.initial_walletcapture = False
        self.bal : List[UTXO] = []

    def tx(self,ndata):
        sk = ecdsa.SigningKey.from_string(bytes.fromhex(self.priv_key), curve=ecdsa.SECP256k1)
        for t in self.bal:
            if ndata.TA == t.output.amt:
                self.bal.remove(t)
                tx_input = [transaction.INPUT(tx_id = t.tx_id,vout = t.vout, scriptsig = "")]
                tx_output = [transaction.OUTPUT(amt = ndata.TA, scriptpubkey = f"OP_DUP OP_HASH160 {hashlib.sha256(ndata.aor.encode()).hexdigest()} OP_EQUALVERIFY OP_CHECKSIG")]

                #digital signature 
                ds = str(len(tx_input))
                for e in tx_input:
                    ds += (e.tx_id + str(e.vout) + t.output.scriptpubkey)
                ds += str(len(tx_output))
                for e in tx_output:
                    ds += (str(e.amt) + e.scriptpubkey)
                
                sighash = hashlib.sha256(ds.encode()).digest()
                signature_bytes = sk.sign_deterministic(sighash)
                tx_input[0].scriptsig = f"{signature_bytes.hex()}:{self.pub_key}"

                #transaction id
                tx_id_raw = str(len(tx_input))
                for e in tx_input:
                    tx_id_raw += (e.tx_id + str(e.vout) + e.scriptsig)
                tx_id_raw += str(len(tx_output))
                for e in tx_output:
                    tx_id_raw += (str(e.amt) + e.scriptpubkey)

                trans = transaction(tx_id = hashlib.sha256(tx_id_raw.encode()).hexdigest(),inputs = tx_input , outputs = tx_output)
                pool.add_to_mempool(trans)
                return

        for t in self.bal:
            if t.output.amt > ndata.TA:
                self.bal.remove(t)
                tx_input = [transaction.INPUT(tx_id = t.tx_id,vout = t.vout, scriptsig = "")]
                tx_output = [transaction.OUTPUT(amt = ndata.TA, scriptpubkey = f"OP_DUP OP_HASH160 {hashlib.sha256(ndata.aor.encode()).hexdigest()} OP_EQUALVERIFY OP_CHECKSIG"),transaction.OUTPUT(amt = t.output.amt - ndata.TA , scriptpubkey = f"OP_DUP OP_HASH160 {hashlib.sha256(self.pub_key.encode()).hexdigest()} OP_EQUALVERIFY OP_CHECKSIG")]

                #digital signature 
                ds = str(len(tx_input))
                for e in tx_input:
                    ds += (e.tx_id + str(e.vout) + t.output.scriptpubkey)
                ds += str(len(tx_output))
                for e in tx_output:
                    ds += (str(e.amt) + e.scriptpubkey)

                sighash = hashlib.sha256(ds.encode()).digest()
                signature_bytes = sk.sign_deterministic(sighash)
                tx_input[0].scriptsig = f"{signature_bytes.hex()}:{self.pub_key}"
                

                #transaction id
                tx_id_raw = str(len(tx_input))
                for e in tx_input:
                    tx_id_raw += (e.tx_id + str(e.vout) + e.scriptsig)
                tx_id_raw += str(len(tx_output))
                for e in tx_output:
                    tx_id_raw += (str(e.amt) + e.scriptpubkey)
                
                trans = transaction(tx_id = hashlib.sha256(tx_id_raw.encode()).hexdigest(),inputs = tx_input , outputs = tx_output)
                pool.add_to_mempool(trans)
                return
            
        accum_receipt = []
        amtacc = 0
        
        for t in sorted(self.bal,key=lambda utxo: utxo.output.amt, reverse = True):
            accum_receipt.append(t)
            amtacc += t.output.amt
            if amtacc >= ndata.TA:
                tx_input = []
                for r in accum_receipt:
                    entry = transaction.INPUT(tx_id = r.tx_id, vout = r.vout , scriptsig = "")
                    tx_input.append(entry)

                for r in accum_receipt:
                    self.bal.remove(r)

                tx_output = [transaction.OUTPUT(amt=ndata.TA , scriptpubkey = f"OP_DUP OP_HASH160 {hashlib.sha256(ndata.aor.encode()).hexdigest()} OP_EQUALVERIFY OP_CHECKSIG")] #lock
                if amtacc - ndata.TA > 0:
                    tx_output.append(transaction.OUTPUT(amt=amtacc - ndata.TA , scriptpubkey = f"OP_DUP OP_HASH160 {hashlib.sha256(self.pub_key.encode()).hexdigest()} OP_EQUALVERIFY OP_CHECKSIG")) 


                #digital signature
                for focus in range(len(tx_input)):
                    ds = str(len(tx_input))

                    for j in range(len(tx_input)):
                        if j == focus:
                            ds+= (tx_input[j].tx_id + str(tx_input[j].vout) + accum_receipt[j].output.scriptpubkey) #focus input gets scriptpubkey later used for transaction
                        else:
                            ds+= (tx_input[j].tx_id + str(tx_input[j].vout) + tx_input[j].scriptsig)

                    ds+= str(len(tx_output))
                    for e in tx_output:
                        ds+=(str(e.amt) + e.scriptpubkey)

                    sighash = hashlib.sha256(ds.encode()).digest()
                    signature_bytes = sk.sign_deterministic(sighash)
                    tx_input[focus].scriptsig = f"{signature_bytes.hex()}:{self.pub_key}"

                #transaction id
                raw_tx = str(len(tx_input))

                for e in tx_input:
                    raw_tx+=(e.tx_id + str(e.vout)+ e.scriptsig)

                raw_tx += str(len(tx_output))

                for e in tx_output:
                    raw_tx+=(str(e.amt) + e.scriptpubkey)

                trans = transaction(tx_id = hashlib.sha256(raw_tx.encode()).hexdigest(),inputs = tx_input , outputs = tx_output)
                pool.add_to_mempool(trans)
                return

        print("INSUFFICIENT BALANCE!")
        return

    def update_wal_bal(self):
        target_key = hashlib.sha256(self.pub_key.encode()).hexdigest()
        if self.initial_walletcapture == False:
            c = blockchain.head
            while c is not None:
            
                for t in c.TD:
                    for i,o in enumerate(t.outputs):
                        if target_key in o.scriptpubkey:
                            self.bal.append(UTXO(tx_id = t.tx_id , vout=i , output = o))
                c=c.next
            self.initial_walletcapture = True
            return
        c = blockchain.head
        while c.next is not None:
            c=c.next

        for t in c.TD:
            for i,o in enumerate(t.outputs):
                if target_key in o.scriptpubkey:
                    self.bal.append(UTXO(tx_id = t.tx_id , vout=i , output = o))

        
class UTXOset:
    def __init__(self):
        self.globalUTXOset = {}

    def add_UTXO(self,outputUTXO):
        key = f"{outputUTXO.tx_id}:{outputUTXO.vout}"
        self.globalUTXOset[key] = outputUTXO

#class memPool:
class mempool():
    def __init__(self):
        self.queue = []
        
    def add_to_mempool(self,transaction):
        self.queue.append(transaction)

    def pop_from_mempool(self,transaction = None):
        return self.queue.remove(transaction)
        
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
A = User(name = "A")
B = User(name ="B")
C = User(name ="C")
gen0.add_TA(transaction(tx_id = hashlib.sha256("15_COINS_FOR_USER_A".encode()).hexdigest(),inputs = [transaction.INPUT(tx_id = "" , vout = None , scriptsig = "")], outputs = [transaction.OUTPUT(amt = 15 , scriptpubkey =f"OP_DUP OP_HASH160 {hashlib.sha256(A.public_key.encode()).hexdigest()} OP_EQUALVERIFY OP_CHECKSIG")]))
gen0.block_hash()
genesis_hash_anchor = hashlib.sha256("15_COINS_FOR_USER_A".encode()).hexdigest()
utxoset.add_UTXO(UTXO(tx_id = genesis_hash_anchor, vout = 0 , output = gen0.TD[0].outputs[0]))
A.wallet.update_wal_bal()

A.wallet.tx(ndata(aor=B.public_key,TA =10))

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






             





