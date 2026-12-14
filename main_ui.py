import customtkinter as ctk
import blockchain
import hashlib
import time
import secrets
import ecdsa
import random
import threading

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class WalletVisualiser(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Blockchain")
        self.geometry("1000x650")
        self.resizable(False, False)
        
        # Class attributes to store your backend states permanently across scenes
        self.user1 = None
        self.simulated_network_nodes = []
        
        # S1 Frame setup
        self.s1_frame = ctk.CTkFrame(master=self, fg_color="transparent")
        self.s1_frame.pack(expand=True, fill="both")
        self.identity_label = ctk.CTkLabel(
            master=self.s1_frame, 
            text="USER-1", 
            font=ctk.CTkFont(family="Arial", size=32, weight="bold")
        )
        self.identity_label.pack(pady=(150, 20))

        self.generate_btn = ctk.CTkButton(
            master=self.s1_frame,
            text="Generate Key",
            font=ctk.CTkFont(family="Arial", size=16, weight="bold"),
            width=200,
            height=45,
            corner_radius=8,
            command=self.network_initialization  # ◄── The trigger function link!
        )
        self.generate_btn.pack(pady=10)

        # S2 Toggle configuration state properties
        self.menu_open = False
        self.profile_overlay = None

    def live_network_heartbeat(self):
        """ The continuous live scanning loop that safely updates your UI components. """
        
        # 1. 📊 ACTIVE MEMPOOL LOGIC: Read the raw length of your backend pool queue
        current_mempool_size = len(blockchain.pool.queue)
        # Update your scrollable panel frame text title header dynamically with live stats
        self.mempool_frame.configure(label_text=f"MEMORY POOL QUEUE ({current_mempool_size} UNCONFIRMED TXs)")

        # 2. 🧱 SIMULTANEOUS CHAIN UPDATE LOGIC:
        # Check if a background miner thread found a winning block hash and flipped the race active flag to False
        if not blockchain.blockchain.network_race_active:
            print("🧱 Network Event detected: New Block added to the Ledger!")
            
            # Wipe the old cards, crawl your linked list, and instantly draw the updated 3-card layout carousel
            self.render_blockchain_carousel()
            
            # Reset your central blockchain race flag switch back to True so the network can enter the next round!
            blockchain.blockchain.network_race_active = True

        # 3. 🔄 THE INFINITE LOOP HEARTBEAT:
        # This tells CustomTkinter to call this exact same function again in 300 milliseconds.
        self.after(300, self.live_network_heartbeat)


    def network_initialization(self):
        self.user1 = blockchain.User()

        # Generate the remaining 4 background nodes (1 + 4 = 5 users total)
        self.simulated_network_nodes = [blockchain.User() for _ in range(4)]

        print(f"📊 Primary Wallet initialized: {self.user1.id}")
        for node in self.simulated_network_nodes:
            print(f"🖥️ Background peer running: {node.id}")

        genesis_hash_anchor = hashlib.sha256("15_COINS_FOR_USER_A".encode()).hexdigest()
        blockchain.gen0.add_TA(blockchain.transaction(tx_id = genesis_hash_anchor ,inputs = [blockchain.transaction.INPUT(tx_id = "" , vout = None , scriptsig = "")], outputs = [blockchain.transaction.OUTPUT(amt = 15 , scriptpubkey =f"OP_DUP OP_HASH160 {hashlib.sha256(self.user1.public_key.encode()).hexdigest()} OP_EQUALVERIFY OP_CHECKSIG")]))
        blockchain.gen0.block_hash()
        blockchain.utxoset.add_UTXO(blockchain.UTXO(tx_id = genesis_hash_anchor, vout = 0 , output = blockchain.gen0.TD[0].outputs[0]))
        self.user1.wallet.update_wal_bal()

        self.s1_frame.destroy()
        self.screen_2()

    def screen_2(self):
        self.s2_frame = ctk.CTkFrame(master=self, fg_color="transparent")
        self.s2_frame.pack(expand=True, fill="both")

        self.s2_frame.grid_rowconfigure(0, weight=5)    # Small row height for Header Menu
        self.s2_frame.grid_rowconfigure(1, weight=35)   # Row reserved for Blockchain Carousel
        self.s2_frame.grid_rowconfigure(2, weight=60) 

        self.s2_frame.grid_columnconfigure(0, weight=35) # Left Control Width panel column
        self.s2_frame.grid_columnconfigure(1, weight=65)

        self.header_frame = ctk.CTkFrame(master=self.s2_frame, fg_color="transparent", height=40)
        self.header_frame.grid(row=0, column=0, sticky="nw", padx=15, pady=5)

        self.menu_btn = ctk.CTkButton(
            master=self.header_frame,
            text="≡",
            width=40,
            height=30,
            font=ctk.CTkFont(family="Arial", size=22, weight="bold"),
            corner_radius=6,
            command=self.toggle_profile_menu 
        )
        self.menu_btn.pack()

        # 1. THE BLOCKCHAIN CAROUSEL CONTAINER PANEL
        self.carousel_frame = ctk.CTkFrame(
            master=self.s2_frame, 
            border_width=1, 
            border_color="#333333",
            fg_color="#1E1E1E" 
        )
        self.carousel_frame.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=15, pady=10)
        self.carousel_frame.pack_propagate(False)

        # 2. STATE STORAGE ARRAY FOR LIVE BLOCK CARDS
        self.visible_block_cards = []

        # 🛠️ INSTANTIATE CONTAINER PANEL FOR THE LOWER-LEFT CORNER (Row 2, Column 0)
        self.controls_frame = ctk.CTkFrame(master=self.s2_frame, border_width=1, border_color="#333333")
        self.controls_frame.grid(row=2, column=0, sticky="nsew", padx=(15, 7), pady=(0, 15))

        # 🟢 COMPONENT 4: ACTIVE NETWORK NODES RENDERING ENGINE
        users_title = ctk.CTkLabel(
            master=self.controls_frame, 
            text="ACTIVE NETWORK NODES", 
            font=ctk.CTkFont(size=12, weight="bold"), 
            text_color="#888888"
        )
        users_title.pack(anchor="w", padx=15, pady=(10, 2))

        # Bundle your primary wallet alongside your backend simulation peer miners array
        all_live_nodes = [self.user1] + self.simulated_network_nodes
        for node in all_live_nodes:
            node_type = " (You - Wallet)" if node == self.user1 else " (Peer - Miner)"
            node_row = ctk.CTkLabel(
                master=self.controls_frame, 
                text=f"🟢 {node.id}{node_type} - Key: {node.public_key[:12]}...",
                font=ctk.CTkFont(family="Courier", size=11)
            )
            node_row.pack(anchor="w", padx=15, pady=1)
                # 💸 TRANSACTION CONTROL INPUTS

        tx_title = ctk.CTkLabel(master=self.controls_frame, text="SEND TRANSFERS", font=ctk.CTkFont(size=12, weight="bold"), text_color="#888888")
        tx_title.pack(anchor="w", padx=15, pady=(10, 2))

        # Input field to capture the target destination receiver key
        peer_options = [node.id for node in self.simulated_network_nodes]
        self.recipient_dropdown = ctk.CTkOptionMenu(
            master=self.controls_frame,
            values=peer_options,
            height=32
        )
        self.recipient_dropdown.pack(fill="x", padx=15, pady=4)

        # Input field to capture the numeric transfer token amount
        self.amount_entry = ctk.CTkEntry(master=self.controls_frame, placeholder_text="Token Amount (e.g. 5)...", height=35)
        self.amount_entry.pack(fill="x", padx=15, pady=5)

        # Button to manually sign and submit User-1's transaction payload to the mempool
        self.send_btn = ctk.CTkButton(master=self.controls_frame, text="Submit Transaction", height=35, command=self.handle_manual_transaction)
        self.send_btn.pack(fill="x", padx=15, pady=10)

        # ⛏️ THE BIG CONCURRENT MINING RACE TRIGGER BUTTON
        self.mine_btn = ctk.CTkButton(
            master=self.controls_frame, 
            text="🚀 START MINING COMPETITION", 
            fg_color="#27AE60", 
            hover_color="#219653",
            height=45, 
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self.trigger_randomized_miner_race # Links to our new drafting logic!
        )
        self.mine_btn.pack(fill="x", padx=15, pady=(10, 5))

        # A tracking label to display who is currently competing at the bottom of the dashboard
        self.race_status_label = ctk.CTkLabel(master=self.controls_frame, text="Network Idle • Ready for next block race", font=ctk.CTkFont(size=12), text_color="#888888")
        self.race_status_label.pack(pady=5)

        # 🛠️ INSTANTIATE THE SCROLLABLE MEMPOOL ON THE RIGHT SIDE (Row 2, Column 1)
        self.mempool_frame = ctk.CTkScrollableFrame(
            master=self.s2_frame, 
            border_width=1, 
            border_color="#333333", 
            label_text="MEMORY POOL QUEUE"
        )
        self.mempool_frame.grid(row=2, column=1, sticky="nsew", padx=(7, 15), pady=(0, 15))

        # Initial trigger to draw the Genesis Block, then engage the asynchronous live monitoring heartbeat loop
        self.render_blockchain_carousel()
        self.live_network_heartbeat()


    def handle_manual_transaction(self):
        selected_id = self.recipient_dropdown.get()
        amount_str = self.amount_entry.get()

        if not amount_str:
            print("⚠️ Input Error: Enter a token amount.")
            return

        # Find the matching User object to grab their real public key
        target_user = next((node for node in self.simulated_network_nodes if node.id == selected_id), None)

        try:
            tokens_to_send = int(amount_str)
            tx_data_payload = blockchain.ndata(aor=target_user.public_key, TA=tokens_to_send)
            new_tx = self.user1.wallet.tx(tx_data_payload)

            if new_tx:
                print(f"💸 Sent {tokens_to_send} tokens to {selected_id} ({target_user.public_key[:10]}...)")
                self.amount_entry.delete(0, "end")
        except ValueError:
            print("⚠️ Input Error: Token amount must be a number.")


    def trigger_randomized_miner_race(self):
        """ Drafts random miners from the user pool and kicks off parallel background execution loops. """
        # A. MEMPOOL PROTECTION CHECK: Stop the race if there are zero transactions to confirm
        if len(blockchain.pool.queue) == 0:
            self.race_status_label.configure(text="❌ Aborted: No unconfirmed transactions in Mempool!", text_color="#FF3333")
            return

        # B. DYNAMIC MINER SELECTION ENGINE
        # Group your primary user and the background simulation peers into one master network array
        master_user_pool = [self.user1] + self.simulated_network_nodes

        # Randomly draft exactly 3 users out of the 5 available nodes to act as the active miners for this round!
        active_miners_drafted = random.sample(master_user_pool, 3) [2]

        # Format their tracking string IDs cleanly to display them live at the bottom of the wireframe dashboard
        competing_ids_str = ", ".join([miner.id for miner in active_miners_drafted])
        self.race_status_label.configure(
            text=f"⛏️ ACTIVE RACE: {competing_ids_str} are computing hashes...", 
            text_color="#FFCC00"
        )
        print(f"🎲 Draft Complete! Competing nodes for this round: {competing_ids_str}")

        # C. RE-ARM THE NETWORK CORE CENTRAL SWITCHES
        blockchain.blockchain.network_race_active = True

        # D. LAUNCH THE CONCURRENT THREAD BACKGROUND CHANNELS
        # Spin up parallel execution threads specifically assigned ONLY to the 3 randomly drafted miner objects
        for miner in active_miners_drafted:
            # Targets the real .mine() loop function inside your Miner class architecture!
            miner_thread = threading.Thread(target=miner.miner.mine)
            # Daemon threads shut down automatically if you close the master desktop window application frame
            miner_thread.daemon = True 
            miner_thread.start()

    def handle_manual_transaction(self):
        """ Captures text box string payload data entries and submits a real signed transaction to the mempool. """
        target_address = self.recipient_entry.get()
        amount_str = self.amount_entry.get()

        if not target_address or not amount_str:
            print("⚠️ Input Error: Transaction entry boxes cannot be blank.")
            return

        try:
            tokens_to_send = int(amount_str)
            # Call your native, cryptographic backend wallet signing pipeline!
            tx_data_payload = blockchain.ndata(aor=target_address, TA=tokens_to_send)
            new_tx = self.user1.wallet.tx(tx_data_payload)

            if new_tx:
                print(f"💸 Broadcast Success! Transaction {new_tx.tx_id[:16]}... pushed to mempool.")
                # Clear out the text entry boxes automatically for your next entry setup
                self.recipient_entry.delete(0, "end")
                self.amount_entry.delete(0, "end")
        except ValueError:
            print("⚠️ Input Error: Token amount values must be valid integer numbers.")

        
    def render_blockchain_carousel(self):
        """ Clears out the current carousel viewport and draws the latest 3 blocks in your chain. """
        for card in self.visible_block_cards:
            card.destroy()
        self.visible_block_cards = []

        all_blocks = []
        c = blockchain.blockchain.head 
        while c is not None:
            all_blocks.append(c)
            c = c.next

        latest_three_blocks = all_blocks[-3:]

        for block in latest_three_blocks:
            block_card = ctk.CTkFrame(
                master=self.carousel_frame, 
                width=280, 
                height=180, 
                corner_radius=10, 
                border_width=1, 
                border_color="#444444",
                fg_color="#2A2A2A" 
            )
            block_card.pack(side="left", padx=15, pady=15)
            block_card.pack_propagate(False)

            title_text = f"GENESIS BLOCK" if block.parent_ad == "0"*64 else f"BLOCK {all_blocks.index(block)}"
            b_title = ctk.CTkLabel(master=block_card, text=title_text, font=ctk.CTkFont(size=14, weight="bold"))
            b_title.pack(pady=(10, 5))

            b_hash = ctk.CTkLabel(master=block_card, text=f"HASH: {block.block_ad[:16]}...", font=ctk.CTkFont(family="Courier", size=11), text_color="#00FFCC")
            b_hash.pack(pady=2)

            b_merkle = ctk.CTkLabel(master=block_card, text=f"NONCE: {block.winning_nonce}", font=ctk.CTkFont(family="Courier", size=11), text_color="#888888")
            b_merkle.pack(pady=2)

            b_tx_count = ctk.CTkLabel(master=block_card, text=f"TX INHERITED: {len(block.TD)}", font=ctk.CTkFont(size=12))
            b_tx_count.pack(pady=5)

            self.visible_block_cards.append(block_card)


    def toggle_profile_menu(self):
        # 1. CLOSE GATE: If the menu is open, destroy it and flip the switch back
        if self.menu_open:
            if self.profile_overlay:
                self.profile_overlay.destroy()
            self.menu_open = False
            return

        # 2. OPEN GATE: Build the panel container frame
        self.menu_open = True
        
        self.profile_overlay = ctk.CTkFrame(master=self.s2_frame, width=320, border_width=1, border_color="#333333")
        self.profile_overlay.grid(row=1, column=0, rowspan=2, sticky="nsw", padx=15, pady=(0, 15))
        self.profile_overlay.grid_propagate(False)

        # Calculate User-1's current unspent ledger balances
        current_bal = sum([u.output.amt for u in self.user1.wallet.bal])

        # A. WIDGET 1: THE BIG ACCOUNT BALANCE DISPLAY
        bal_title = ctk.CTkLabel(master=self.profile_overlay, text="ACCOUNT BALANCE", font=ctk.CTkFont(size=12, weight="bold"), text_color="#888888")
        bal_title.pack(pady=(40, 5))
        
        bal_val = ctk.CTkLabel(master=self.profile_overlay, text=f"{current_bal} TOKENS", font=ctk.CTkFont(size=28, weight="bold"))
        bal_val.pack(pady=(0, 40))

        # B. WIDGET 2: THE PUBLIC KEY FIELD PANEL
        pub_title = ctk.CTkLabel(master=self.profile_overlay, text="PUBLIC KEY ADDRESS", font=ctk.CTkFont(size=11, weight="bold"), text_color="#888888")
        pub_title.pack(anchor="w", padx=20)
        
        pub_entry = ctk.CTkEntry(master=self.profile_overlay, height=30, font=ctk.CTkFont(size=11))
        pub_entry.insert(0, self.user1.public_key)
        pub_entry.configure(state="readonly")
        pub_entry.pack(fill="x", padx=20, pady=(5, 25))

        # C. WIDGET 3: THE OBFUSCATED PRIVATE KEY HOVER PANEL
        priv_title = ctk.CTkLabel(master=self.profile_overlay, text="PRIVATE SECRET KEY (HOVER TO REVEAL)", font=ctk.CTkFont(size=11, weight="bold"), text_color="#888888")
        priv_title.pack(anchor="w", padx=20)

        self.priv_entry = ctk.CTkEntry(master=self.profile_overlay, height=30, font=ctk.CTkFont(size=11), show="•")
        self.priv_entry.insert(0, self.user1.private_key)
        self.priv_entry.configure(state="readonly")
        self.priv_entry.pack(fill="x", padx=20, pady=(5, 20))

        # THE HOVER BINDINGS: Hooks mouse entry and exit tracking directly to character state swappers!
        self.priv_entry.bind("<Enter>", lambda event: self.priv_entry.configure(show=""))
        self.priv_entry.bind("<Leave>", lambda event: self.priv_entry.configure(show="•"))


if __name__ == "__main__":
    app = WalletVisualiser()
    app.mainloop()
