import customtkinter as ctk
from PIL import Image
import random
import time

# Set appearance mode
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class ToolTip:
    """Create a tooltip for a given widget"""
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tip_window = None
        self.id = None
        self.x = self.y = 0
        self.widget.bind("<Enter>", self.enter)
        self.widget.bind("<Leave>", self.leave)
        self.widget.bind("<ButtonPress>", self.leave)

    def enter(self, event=None):
        self.schedule()

    def leave(self, event=None):
        self.unschedule()
        self.hide_tooltip()

    def schedule(self):
        self.unschedule()
        self.id = self.widget.after(500, self.show_tooltip)

    def unschedule(self):
        id = self.id
        self.id = None
        if id:
            self.widget.after_cancel(id)

    def show_tooltip(self):
        if self.tip_window:
            return
        # Calculate position
        x = self.widget.winfo_rootx() + self.widget.winfo_width() + 5
        y = self.widget.winfo_rooty() + (self.widget.winfo_height() // 2)
        
        # Create tooltip window
        self.tip_window = tw = ctk.CTkToplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        
        # Create label with tooltip text
        label = ctk.CTkLabel(tw, text=self.text, justify="left",
                            corner_radius=3, wraplength=250,
                            fg_color="#333333", text_color="white")
        label.pack(ipadx=5, ipady=5)

    def hide_tooltip(self):
        if self.tip_window:
            self.tip_window.destroy()
            self.tip_window = None

class GameGUI(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Configure main window
        self.title("Battle Game")
        self.geometry("1000x700")

        # Game state variables
        self.player_hp = 50
        self.player_max_hp = 50
        self.player_shield = 0
        self.player_money = 10
        self.critical_hits_left = 0  # For wheel effect
        self.critical_hits_chance = 0.1  # Base critical chance
        # Level affects max HP and money gain
        self.player_level = {"Health_Max": 1, "Regen": 1, "Money": 1}
        self.player_upgrade_costs = {"Health_Max": 10, "Regen": 15, "Money": 20}

        self.opponent_hp = 50
        self.opponent_max_hp = 50
        self.opponent_shield = 0
        self.opponent_money = 10
        self.opponent_critical_hits_left = 0  # For wheel effect
        self.opponent_critical_hits_chance = 0.1  # Base critical chance
        self.opponent_status = {}  # Store shock, fire, etc.
        # Level affects max HP and money gain
        self.opponent_level = {"Health_Max": 1, "Regen": 1, "Money": 1}
        self.opponent_upgrade_costs = {"Health_Max": 10, "Regen": 15, "Money": 20}

        self.player_status = {}  # Store player status effects
        
        # Track turns for AI upgrade frequency
        self.turn_count = 0

        # Skill descriptions
        self.skill_descriptions = {
            "throw_ball": "Throw Ball\nCost: $1\nDeals 1 damage (2 on critical hit)\n10% critical chance\n(Can use once per turn)",
            "fencing": "Fencing\nCost: $4\nDeals 4 damage (6 on critical hit)\n10% critical chance\n(Can use once per turn)",
            "electric_shock": "Electric Shock\nCost: $7\nDeals 1 damage per turn (non-stackable)\nApplies Shock status for 3 turns",
            "set_fire": "Set Fire\nCost: $10\nDeals 4 damage per turn (stackable: +2 per stack)\nApplies Fire status",
            "arrow_shot": "Arrow Shot\nCost: $5\nDeals 5 damage (7 on critical hit)\n+1 damage if target is Shocked\n+2 damage per Fire stack\n10% critical chance\n(Can use once per turn)",
            "remove_status": "Remove Status\nCost: $15\nRemoves all Shock and Fire effects from target",
            "instant_heal": "Instant Heal\nCost: $20\nRestores +15 HP",
            "defense_shield": "Defense Shield\nCost: $16\nGrants +10 shield",
            "upgrade_health": "Upgrade Health\nIncreases maximum HP by 10\nCost increases with each level",
            "upgrade_regen": "Upgrade Regeneration\nIncreases HP regeneration per turn\nCost increases with each level",
            "upgrade_money": "Upgrade Income\nIncreases money gained per turn\nCost increases with each level",
            "end_turn": "End your turn\nOpponent will take their action\nYou'll regenerate HP and gain money",
            "reset_game": "Reset the game\nStart a new battle from scratch"
        }

        # Create interface
        self.create_widgets()

    def create_widgets(self):
        # Use grid layout
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=2)
        self.grid_columnconfigure(2, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=2)
        self.grid_rowconfigure(2, weight=1)

        # Left - Player status panel
        player_frame = ctk.CTkFrame(self)
        player_frame.grid(row=0, column=0, rowspan=3,
                          padx=10, pady=10, sticky="nsew")

        ctk.CTkLabel(player_frame, text="Player Status",
                     font=ctk.CTkFont(size=20, weight="bold")).pack(pady=10)

        # HP and shield display
        self.hp_label = ctk.CTkLabel(
            player_frame, text=f"HP: {self.player_hp}/{self.player_max_hp}")
        self.hp_label.pack(pady=5)
        ToolTip(self.hp_label, "Your current and maximum health points")

        self.shield_label = ctk.CTkLabel(
            player_frame, text=f"Shield: {self.player_shield}")
        self.shield_label.pack(pady=5)
        ToolTip(self.shield_label, "Damage absorption before HP is reduced")

        # Money and level display
        self.money_label = ctk.CTkLabel(
            player_frame, text=f"Money: ${self.player_money}")
        self.money_label.pack(pady=5)
        ToolTip(self.money_label, "Currency used to perform actions")

        # Level display
        ctk.CTkLabel(player_frame, text="Levels:").pack(pady=(10, 5))
        self.health_level_label = ctk.CTkLabel(
            player_frame, text=f"Health: {self.player_level['Health_Max']}")
        self.health_level_label.pack(pady=2)
        ToolTip(self.health_level_label, "Increases your maximum HP")
        
        self.regen_level_label = ctk.CTkLabel(
            player_frame, text=f"Regen: {self.player_level['Regen']}")
        self.regen_level_label.pack(pady=2)
        ToolTip(self.regen_level_label, "Increases HP regeneration per turn")
        
        self.money_level_label = ctk.CTkLabel(
            player_frame, text=f"Money: {self.player_level['Money']}")
        self.money_level_label.pack(pady=2)
        ToolTip(self.money_level_label, "Increases money gained per turn")

        # Status effects display
        ctk.CTkLabel(player_frame, text="Status Effects:").pack(pady=(20, 5))
        self.status_frame = ctk.CTkFrame(player_frame)
        self.status_frame.pack(pady=5, fill="x", padx=10)
        ToolTip(self.status_frame, "Active status effects on your character")

        # Center - Skill area and battle log
        center_frame = ctk.CTkFrame(self)
        center_frame.grid(row=1, column=1, padx=10, pady=10, sticky="nsew")
        center_frame.grid_columnconfigure(0, weight=1)
        center_frame.grid_rowconfigure(0, weight=1)
        center_frame.grid_rowconfigure(1, weight=2)

        # Skill button area
        skills_frame = ctk.CTkFrame(center_frame)
        skills_frame.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        skills_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)
        skills_frame.grid_rowconfigure((0, 1), weight=1)

        # Create skill buttons
        skills = [
            ("Throw Ball", self.throw_ball, 1, "throw_ball"),
            ("Fencing", self.fencing, 4, "fencing"),
            ("Electric Shock", self.electric_shock, 7, "electric_shock"),
            ("Set Fire", self.set_fire, 10, "set_fire"),
            ("Arrow Shot", self.arrow_shot, 5, "arrow_shot"),
            ("Remove Status", self.remove_status, 15, "remove_status"),
            ("Instant Heal", self.instant_heal, 20, "instant_heal"),
            ("Defense Shield", self.defense_shield, 16, "defense_shield")
        ]

        for i, (name, command, cost, desc_key) in enumerate(skills):
            btn = ctk.CTkButton(
                skills_frame,
                text=f"{name}\n(Cost: ${cost})",
                command=command,
                height=50,
                width=120
            )
            btn.grid(row=i//4, column=i % 4, padx=5, pady=5)
            
            # Add tooltip
            ToolTip(btn, self.skill_descriptions[desc_key])

        # Upgrade buttons frame
        upgrade_frame = ctk.CTkFrame(center_frame)
        upgrade_frame.grid(row=1, column=0, padx=10, pady=5, sticky="nsew")
        upgrade_frame.grid_columnconfigure((0, 1, 2), weight=1)
        
        ctk.CTkLabel(upgrade_frame, text="Upgrades", 
                    font=ctk.CTkFont(weight="bold")).grid(row=0, column=0, columnspan=3, pady=5)
        
        self.upgrade_health_btn = ctk.CTkButton(
            upgrade_frame, 
            text=f"Upgrade Health (${self.player_upgrade_costs['Health_Max']})",
            command=lambda: self.upgrade("Health_Max")
        )
        self.upgrade_health_btn.grid(row=1, column=0, padx=5, pady=5)
        ToolTip(self.upgrade_health_btn, self.skill_descriptions["upgrade_health"])
        
        self.upgrade_regen_btn = ctk.CTkButton(
            upgrade_frame, 
            text=f"Upgrade Regen (${self.player_upgrade_costs['Regen']})",
            command=lambda: self.upgrade("Regen")
        )
        self.upgrade_regen_btn.grid(row=1, column=1, padx=5, pady=5)
        ToolTip(self.upgrade_regen_btn, self.skill_descriptions["upgrade_regen"])
        
        self.upgrade_money_btn = ctk.CTkButton(
            upgrade_frame, 
            text=f"Upgrade Money (${self.player_upgrade_costs['Money']})",
            command=lambda: self.upgrade("Money")
        )
        self.upgrade_money_btn.grid(row=1, column=2, padx=5, pady=5)
        ToolTip(self.upgrade_money_btn, self.skill_descriptions["upgrade_money"])

        # Battle log
        log_frame = ctk.CTkFrame(center_frame)
        log_frame.grid(row=2, column=0, padx=10, pady=10, sticky="nsew")

        self.log_text = ctk.CTkTextbox(log_frame, height=200)
        self.log_text.pack(pady=10, padx=10, fill="both", expand=True)
        self.log_text.insert("0.0", "=== BATTLE STARTED ===\n")
        self.log_text.configure(state="disabled")
        ToolTip(self.log_text, "Battle events and actions log")

        # Wheel display area
        wheel_frame = ctk.CTkFrame(self)
        wheel_frame.grid(row=0, column=1, padx=10, pady=10, sticky="nsew")

        ctk.CTkLabel(wheel_frame, text="Lucky Wheel",
                     font=ctk.CTkFont(size=16, weight="bold")).pack(pady=5)
        self.wheel_status = ctk.CTkLabel(wheel_frame, text="Not activated")
        self.wheel_status.pack(pady=5)
        ToolTip(self.wheel_status, "Random bonus effect that may activate at the end of your turn")

        # Right - Opponent status panel
        opponent_frame = ctk.CTkFrame(self)
        opponent_frame.grid(row=0, column=2, rowspan=3,
                            padx=10, pady=10, sticky="nsew")

        ctk.CTkLabel(opponent_frame, text="Opponent Status",
                     font=ctk.CTkFont(size=20, weight="bold")).pack(pady=10)

        self.opponent_hp_label = ctk.CTkLabel(
            opponent_frame, text=f"HP: {self.opponent_hp}/{self.opponent_max_hp}")
        self.opponent_hp_label.pack(pady=5)
        ToolTip(self.opponent_hp_label, "Opponent's current and maximum health points")

        self.opponent_shield_label = ctk.CTkLabel(
            opponent_frame, text=f"Shield: {self.opponent_shield}")
        self.opponent_shield_label.pack(pady=5)
        ToolTip(self.opponent_shield_label, "Opponent's damage absorption")

        # Opponent money display
        self.opponent_money_label = ctk.CTkLabel(
            opponent_frame, text=f"Money: ${self.opponent_money}")
        self.opponent_money_label.pack(pady=5)
        ToolTip(self.opponent_money_label, "Opponent's currency for actions")

        # Opponent level display
        ctk.CTkLabel(opponent_frame, text="Levels:").pack(pady=(10, 5))
        self.opponent_health_level_label = ctk.CTkLabel(
            opponent_frame, text=f"Health: {self.opponent_level['Health_Max']}")
        self.opponent_health_level_label.pack(pady=2)
        ToolTip(self.opponent_health_level_label, "Opponent's maximum HP level")
        
        self.opponent_regen_level_label = ctk.CTkLabel(
            opponent_frame, text=f"Regen: {self.opponent_level['Regen']}")
        self.opponent_regen_level_label.pack(pady=2)
        ToolTip(self.opponent_regen_level_label, "Opponent's HP regeneration level")
        
        self.opponent_money_level_label = ctk.CTkLabel(
            opponent_frame, text=f"Money: {self.opponent_level['Money']}")
        self.opponent_money_level_label.pack(pady=2)
        ToolTip(self.opponent_money_level_label, "Opponent's money gain level")

        # Opponent status effects display
        ctk.CTkLabel(opponent_frame, text="Status Effects:").pack(pady=(20, 5))
        self.opponent_status_frame = ctk.CTkFrame(opponent_frame)
        self.opponent_status_frame.pack(pady=5, fill="x", padx=10)
        ToolTip(self.opponent_status_frame, "Active status effects on opponent")

        # Bottom - Control buttons
        control_frame = ctk.CTkFrame(self)
        control_frame.grid(row=2, column=1, padx=10, pady=10, sticky="ew")

        end_turn_btn = ctk.CTkButton(
            control_frame, text="End Turn", command=self.end_turn)
        end_turn_btn.pack(side="right", padx=10)
        ToolTip(end_turn_btn, self.skill_descriptions["end_turn"])

        reset_btn = ctk.CTkButton(
            control_frame, text="Reset Game", command=self.reset_game)
        reset_btn.pack(side="left", padx=10)
        ToolTip(reset_btn, self.skill_descriptions["reset_game"])

    def update_status_display(self):
        # Update player status display
        self.hp_label.configure(
            text=f"HP: {self.player_hp}/{self.player_max_hp}")
        self.shield_label.configure(text=f"Shield: {self.player_shield}")
        self.money_label.configure(text=f"Money: ${self.player_money}")
        
        # Update level displays
        self.health_level_label.configure(text=f"Health: {self.player_level['Health_Max']}")
        self.regen_level_label.configure(text=f"Regen: {self.player_level['Regen']}")
        self.money_level_label.configure(text=f"Money: {self.player_level['Money']}")
        
        # Update upgrade button costs
        self.upgrade_health_btn.configure(text=f"Upgrade Health (${self.player_upgrade_costs['Health_Max']})")
        self.upgrade_regen_btn.configure(text=f"Upgrade Regen (${self.player_upgrade_costs['Regen']})")
        self.upgrade_money_btn.configure(text=f"Upgrade Money (${self.player_upgrade_costs['Money']})")

        # Update opponent status display
        self.opponent_hp_label.configure(
            text=f"HP: {self.opponent_hp}/{self.opponent_max_hp}")
        self.opponent_shield_label.configure(
            text=f"Shield: {self.opponent_shield}")
        self.opponent_money_label.configure(text=f"Money: ${self.opponent_money}")
        
        # Update opponent level displays
        self.opponent_health_level_label.configure(text=f"Health: {self.opponent_level['Health_Max']}")
        self.opponent_regen_level_label.configure(text=f"Regen: {self.opponent_level['Regen']}")
        self.opponent_money_level_label.configure(text=f"Money: {self.opponent_level['Money']}")

        # Clear status frames and re-add status labels
        for widget in self.status_frame.winfo_children():
            widget.destroy()

        for status, value in self.player_status.items():
            ctk.CTkLabel(self.status_frame,
                         text=f"{status}: {value}").pack(pady=2)

        for widget in self.opponent_status_frame.winfo_children():
            widget.destroy()

        for status, value in self.opponent_status.items():
            ctk.CTkLabel(self.opponent_status_frame,
                         text=f"{status}: {value}").pack(pady=2)

    def add_log(self, message, category="info"):
        self.log_text.configure(state="normal")
        
        # Add timestamp and formatting based on category
        timestamp = time.strftime("%H:%M:%S")
        
        if category == "player":
            formatted_message = f"[{timestamp}] > {message}\n"
        elif category == "opponent":
            formatted_message = f"[{timestamp}] < {message}\n"
        elif category == "system":
            formatted_message = f"[{timestamp}] *** {message} ***\n"
        elif category == "damage":
            formatted_message = f"[{timestamp}] ! {message} !\n"
        elif category == "heal":
            formatted_message = f"[{timestamp}] + {message} +\n"
        elif category == "status":
            formatted_message = f"[{timestamp}] ~ {message} ~\n"
        elif category == "money":
            formatted_message = f"[{timestamp}] $ {message} $\n"
        elif category == "wheel":
            formatted_message = f"[{timestamp}] ☆ {message} ☆\n"
        else:
            formatted_message = f"[{timestamp}] - {message}\n"
            
        self.log_text.insert("end", formatted_message)
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def throw_ball(self):
        # Implement Throw Ball skill logic
        damage = 1
        cost = 1
        if self.player_money < cost:
            self.add_log("Not enough money to use Throw Ball!", "system")
            return
        else:
            self.player_money -= cost
            self.update_status_display()
            self.add_log(f"Used Throw Ball (Cost: ${cost})", "player")
            
        # 10% critical chance
        if random.random() < self.critical_hits_chance or self.critical_hits_left > 0:
            damage *= 2
            self.add_log(f"Critical hit! Throw Ball deals {damage} damage!", "damage")
            if self.critical_hits_left > 0:
                self.critical_hits_left -= 1
                self.add_log(
                    f"{self.critical_hits_left} critical hits left from wheel effect.", "status")
        else:
            self.add_log("Throw Ball deals 1 damage!", "damage")

        self.apply_damage_to_opponent(damage)

    def fencing(self):
        # Implement Fencing skill logic
        damage = 4
        cost = 4
        if self.player_money < cost:
            self.add_log("Not enough money to use Fencing!", "system")
            return
        else:
            self.player_money -= cost
            self.update_status_display()
            self.add_log(f"Used Fencing (Cost: ${cost})", "player")
            
        if random.random() < self.critical_hits_chance or self.critical_hits_left > 0:
            damage *= 2
            self.add_log(f"Critical hit! Fencing deals {damage} damage!", "damage")
            if self.critical_hits_left > 0:
                self.critical_hits_left -= 1
                self.add_log(
                    f"{self.critical_hits_left} critical hits left from wheel effect.", "status")
        else:
            self.add_log("Fencing deals 4 damage!", "damage")

        self.apply_damage_to_opponent(damage)

    def electric_shock(self):
        # Implement Electric Shock skill logic
        cost = 7
        if self.player_money < cost:
            self.add_log("Not enough money to use Electric Shock!", "system")
            return
        else:
            self.player_money -= cost
            self.update_status_display()
            self.add_log(f"Used Electric Shock (Cost: ${cost})", "player")
            
        self.opponent_status["Shock"] = 3  # Lasts for 3 turns
        self.add_log("Electric Shock! Opponent will take 1 damage per turn for 3 turns", "status")
        self.update_status_display()

    def set_fire(self):
        # Implement Set Fire skill logic
        cost = 10
        if self.player_money < cost:
            self.add_log("Not enough money to use Set Fire!", "system")
            return
        else:
            self.player_money -= cost
            self.update_status_display()
            self.add_log(f"Used Set Fire (Cost: ${cost})", "player")
            
        if "Fire" in self.opponent_status:
            self.opponent_status["Fire"] += 1
            damage = 2 + (self.opponent_status["Fire"] * 2)
        else:
            self.opponent_status["Fire"] = 1
            damage = 4
            
        self.add_log(
            f"Set Fire! Opponent will take {damage} damage per turn (Stack: {self.opponent_status['Fire']})", "status")
        self.update_status_display()

    def arrow_shot(self):
        # Implement Arrow Shot skill logic
        cost = 5
        if self.player_money < cost:
            self.add_log("Not enough money to use Arrow Shot!", "system")
            return
        else:
            self.player_money -= cost
            self.update_status_display()
            self.add_log(f"Used Arrow Shot (Cost: ${cost})", "player")
            
        damage = 5
        if random.random() < self.critical_hits_chance or self.critical_hits_left > 0:
            damage = 7
            self.add_log(f"Critical hit! Arrow Shot base damage: {damage}!", "damage")
            if self.critical_hits_left > 0:
                self.critical_hits_left -= 1
                self.add_log(
                    f"{self.critical_hits_left} critical hits left from wheel effect.", "status")
        else:
            self.add_log("Arrow Shot base damage: 5!", "damage")

        # Shock status bonus
        if "Shock" in self.opponent_status:
            damage += 1
            self.add_log("Shock status bonus: +1 damage", "status")

        # Fire status bonus
        if "Fire" in self.opponent_status:
            fire_bonus = self.opponent_status["Fire"] * 2
            damage += fire_bonus
            self.add_log(f"Fire status bonus: +{fire_bonus} damage", "status")

        self.apply_damage_to_opponent(damage)

    def remove_status(self):
        # Implement Remove Status skill logic
        cost = 15
        if self.player_money < cost:
            self.add_log("Not enough money to use Remove Status!", "system")
            return
        else:
            self.player_money -= cost
            self.update_status_display()
            self.add_log(f"Used Remove Status (Cost: ${cost})", "player")
            
        if self.opponent_status:
            self.add_log("Removed all status effects from opponent!", "status")
            self.opponent_status = {}
        else:
            self.add_log("No status effects to remove!", "system")
        self.update_status_display()

    def instant_heal(self):
        # Implement Instant Heal skill logic
        cost = 20
        if self.player_money < cost:
            self.add_log("Not enough money to use Instant Heal!", "system")
            return
        else:
            self.player_money -= cost
            self.update_status_display()
            self.add_log(f"Used Instant Heal (Cost: ${cost})", "player")
            
        heal_amount = 15
        self.player_hp = min(self.player_max_hp, self.player_hp + heal_amount)
        self.add_log(f"Healed {heal_amount} HP!", "heal")
        self.update_status_display()

    def defense_shield(self):
        # Implement Defense Shield skill logic
        cost = 16
        if self.player_money < cost:
            self.add_log("Not enough money to use Defense Shield!", "system")
            return
        else:
            self.player_money -= cost
            self.update_status_display()
            self.add_log(f"Used Defense Shield (Cost: ${cost})", "player")
            
        shield_amount = 10
        self.player_shield += shield_amount
        self.add_log(f"Gained {shield_amount} shield!", "status")
        self.update_status_display()

    def apply_damage_to_opponent(self, damage):
        # Apply damage to opponent, considering shield
        actual_damage = damage

        if self.opponent_shield > 0:
            if damage <= self.opponent_shield:
                self.opponent_shield -= damage
                actual_damage = 0
                self.add_log(f"Opponent's shield absorbed {damage} damage!", "status")
            else:
                actual_damage = damage - self.opponent_shield
                self.opponent_shield = 0
                self.add_log(f"Opponent's shield was broken!", "status")

        self.opponent_hp -= actual_damage
        self.add_log(f"Dealt {actual_damage} damage to opponent!", "damage")

        if self.opponent_hp <= 0:
            self.add_log("You defeated the opponent!", "system")
            self.victory()

        self.update_status_display()

    def apply_damage_to_player(self, damage):
        # Apply damage to player, considering shield
        actual_damage = damage

        if self.player_shield > 0:
            if damage <= self.player_shield:
                self.player_shield -= damage
                actual_damage = 0
                self.add_log(f"Your shield absorbed {damage} damage!", "status")
            else:
                actual_damage = damage - self.player_shield
                self.player_shield = 0
                self.add_log(f"Your shield was broken!", "status")

        self.player_hp -= actual_damage
        self.add_log(f"Opponent dealt {actual_damage} damage to you!", "damage")

        if self.player_hp <= 0:
            self.add_log("You were defeated!", "system")
            self.defeat()

        self.update_status_display()

    def end_turn(self):
        # Handle end of turn logic
        self.add_log("=== TURN ENDED ===", "system")
        self.turn_count += 1

        # Handle damage over time effects on opponent
        if "Shock" in self.opponent_status:
            self.apply_damage_to_opponent(1)
            self.opponent_status["Shock"] -= 1
            if self.opponent_status["Shock"] <= 0:
                del self.opponent_status["Shock"]
                self.add_log("Shock effect ended on opponent", "status")
            else:
                self.add_log("Shock effect: Opponent takes 1 damage", "status")

        if "Fire" in self.opponent_status:
            fire_damage = 2 + (self.opponent_status["Fire"] * 2)
            self.apply_damage_to_opponent(fire_damage)
            self.add_log(f"Fire effect: Opponent takes {fire_damage} damage", "status")

        # Handle damage over time effects on player
        if "Shock" in self.player_status:
            self.apply_damage_to_player(1)
            self.player_status["Shock"] -= 1
            if self.player_status["Shock"] <= 0:
                del self.player_status["Shock"]
                self.add_log("Shock effect ended on you", "status")
            else:
                self.add_log("Shock effect: You take 1 damage", "status")

        if "Fire" in self.player_status:
            fire_damage = 2 + (self.player_status["Fire"] * 2)
            self.apply_damage_to_player(fire_damage)
            self.add_log(f"Fire effect: You take {fire_damage} damage", "status")

        # 10% chance to activate wheel
        if random.random() < 0.1:
            self.activate_wheel()

        # Player regeneration and money gain
        regen_amount = self.player_level["Regen"]
        self.player_hp = min(self.player_max_hp, self.player_hp + regen_amount)
        self.add_log(f"Regenerated {regen_amount} HP", "heal")

        money_gain = self.player_level["Money"]
        self.player_money += money_gain
        self.add_log(f"Gained ${money_gain} money", "money")

        # AI opponent action and upgrade
        self.opponent_action()
        
        # Opponent regeneration and money gain
        opponent_regen = self.opponent_level["Regen"]
        self.opponent_hp = min(self.opponent_max_hp, self.opponent_hp + opponent_regen)
        self.add_log(f"Opponent regenerated {opponent_regen} HP", "opponent")

        opponent_money_gain = self.opponent_level["Money"]
        self.opponent_money += opponent_money_gain
        self.add_log(f"Opponent gained ${opponent_money_gain} money", "opponent")
        
        # AI opponent upgrade chance (increases with turn count)
        upgrade_chance = min(0.5, 0.1 + (self.turn_count * 0.02))
        if random.random() < upgrade_chance:
            self.opponent_upgrade()
        
        self.update_status_display()

    def activate_wheel(self):
        # Activate wheel effect
        wheel_options = [
            "Instantly restore to max HP + 50% max HP as shield",
            "3 consecutive critical hits",
            "Bomb (deals 100 damage, but cannot kill)"
        ]

        selected = random.choice(wheel_options)
        self.wheel_status.configure(text=selected)
        self.add_log(f"Wheel activated: {selected}", "wheel")

        # Apply wheel effect
        if selected == wheel_options[0]:
            self.player_hp = self.player_max_hp
            self.player_shield += int(self.player_max_hp * 0.5)
            self.add_log("HP restored and shield gained!", "wheel")
        elif selected == wheel_options[1]:
            self.critical_hits_left = 3
            self.add_log("Next 3 attacks will be critical hits!", "wheel")
        elif selected == wheel_options[2]:
            # Bomb effect, deals 100 damage but cannot kill
            damage = min(100, self.opponent_hp - 1)
            self.apply_damage_to_opponent(damage)
            self.add_log(f"Bomb dealt {damage} damage to opponent!", "wheel")

        self.update_status_display()

    def opponent_action(self):
        # AI opponent action logic
        self.add_log("Opponent is taking action...", "opponent")
        
        # Simple AI decision making
        available_actions = []
        
        # Check which actions the opponent can afford
        if self.opponent_money >= 1:
            available_actions.append(("throw_ball", 1))
        if self.opponent_money >= 4:
            available_actions.append(("fencing", 4))
        if self.opponent_money >= 7 and "Shock" not in self.player_status:
            available_actions.append(("electric_shock", 7))
        if self.opponent_money >= 10:
            available_actions.append(("set_fire", 10))
        if self.opponent_money >= 5:
            available_actions.append(("arrow_shot", 5))
        if self.opponent_money >= 15 and self.player_status:
            available_actions.append(("remove_status", 15))
        if self.opponent_money >= 20 and self.opponent_hp < self.opponent_max_hp * 0.5:
            available_actions.append(("instant_heal", 20))
        if self.opponent_money >= 16 and self.opponent_shield < 10:
            available_actions.append(("defense_shield", 16))
            
        # If no actions available, end turn
        if not available_actions:
            self.add_log("Opponent couldn't afford any action!", "opponent")
            return
            
        # Choose a random action from available ones
        action, cost = random.choice(available_actions)
        self.opponent_money -= cost
        
        # Execute the chosen action
        if action == "throw_ball":
            damage = 1
            if random.random() < self.opponent_critical_hits_chance or self.opponent_critical_hits_left > 0:
                damage *= 2
                self.add_log(f"Critical hit! Opponent's Throw Ball deals {damage} damage!", "opponent")
                if self.opponent_critical_hits_left > 0:
                    self.opponent_critical_hits_left -= 1
            else:
                self.add_log("Opponent's Throw Ball deals 1 damage!", "opponent")
            self.apply_damage_to_player(damage)
            
        elif action == "fencing":
            damage = 4
            if random.random() < self.opponent_critical_hits_chance or self.opponent_critical_hits_left > 0:
                damage *= 2
                self.add_log(f"Critical hit! Opponent's Fencing deals {damage} damage!", "opponent")
                if self.opponent_critical_hits_left > 0:
                    self.opponent_critical_hits_left -= 1
            else:
                self.add_log("Opponent's Fencing deals 4 damage!", "opponent")
            self.apply_damage_to_player(damage)
            
        elif action == "electric_shock":
            self.player_status["Shock"] = 3
            self.add_log("Opponent used Electric Shock! You will take 1 damage per turn for 3 turns", "opponent")
            
        elif action == "set_fire":
            if "Fire" in self.player_status:
                self.player_status["Fire"] += 1
                damage = 2 + (self.player_status["Fire"] * 2)
            else:
                self.player_status["Fire"] = 1
                damage = 4
            self.add_log(f"Opponent set you on fire! You will take {damage} damage per turn (Stack: {self.player_status['Fire']})", "opponent")
            
        elif action == "arrow_shot":
            damage = 5
            if random.random() < self.opponent_critical_hits_chance or self.opponent_critical_hits_left > 0:
                damage = 7
                self.add_log(f"Critical hit! Opponent's Arrow Shot deals {damage} damage!", "opponent")
                if self.opponent_critical_hits_left > 0:
                    self.opponent_critical_hits_left -= 1
            else:
                self.add_log("Opponent's Arrow Shot deals 5 damage!", "opponent")

            # Shock status bonus
            if "Shock" in self.player_status:
                damage += 1
                self.add_log("Shock status bonus: +1 damage", "opponent")

            # Fire status bonus
            if "Fire" in self.player_status:
                fire_bonus = self.player_status["Fire"] * 2
                damage += fire_bonus
                self.add_log(f"Fire status bonus: +{fire_bonus} damage", "opponent")

            self.apply_damage_to_player(damage)
            
        elif action == "remove_status":
            if self.player_status:
                self.add_log("Opponent removed all status effects from you!", "opponent")
                self.player_status = {}
            else:
                self.add_log("Opponent tried to remove status effects, but you had none!", "opponent")
                
        elif action == "instant_heal":
            heal_amount = 15
            self.opponent_hp = min(self.opponent_max_hp, self.opponent_hp + heal_amount)
            self.add_log(f"Opponent healed {heal_amount} HP!", "opponent")
            
        elif action == "defense_shield":
            shield_amount = 10
            self.opponent_shield += shield_amount
            self.add_log(f"Opponent gained {shield_amount} shield!", "opponent")
            
        self.update_status_display()

    def opponent_upgrade(self):
        # AI opponent upgrade logic
        affordable_upgrades = []
        
        for attribute, cost in self.opponent_upgrade_costs.items():
            if self.opponent_money >= cost:
                affordable_upgrades.append(attribute)
        
        if not affordable_upgrades:
            return
            
        # Prioritize upgrades based on current situation
        upgrade_priority = []
        
        # If health is low, prioritize health upgrade
        if self.opponent_hp < self.opponent_max_hp * 0.4 and "Health_Max" in affordable_upgrades:
            upgrade_priority.append("Health_Max")
        
        # If player has status effects, prioritize money to afford more actions
        if self.player_status and "Money" in affordable_upgrades:
            upgrade_priority.append("Money")
            
        # If none of the above, choose randomly
        if not upgrade_priority:
            attribute_to_upgrade = random.choice(affordable_upgrades)
        else:
            attribute_to_upgrade = random.choice(upgrade_priority)
            
        cost = self.opponent_upgrade_costs[attribute_to_upgrade]
        self.opponent_money -= cost
        self.opponent_level[attribute_to_upgrade] += 1
        self.opponent_upgrade_costs[attribute_to_upgrade] = int(cost * 1.5)

        # Apply benefits of upgrade
        if attribute_to_upgrade == "Health_Max":
            self.opponent_max_hp = 50 + (self.opponent_level[attribute_to_upgrade] - 1) * 10
            self.opponent_hp = self.opponent_max_hp  # Heal to full on upgrade
            self.add_log(f"Opponent upgraded Health to level {self.opponent_level[attribute_to_upgrade]}! Max HP is now {self.opponent_max_hp}", "opponent")
        elif attribute_to_upgrade == "Regen":
            self.add_log(f"Opponent upgraded Regen to level {self.opponent_level[attribute_to_upgrade]}! Now regenerates {self.opponent_level[attribute_to_upgrade]} HP per turn", "opponent")
        elif attribute_to_upgrade == "Money":
            self.add_log(f"Opponent upgraded Money to level {self.opponent_level[attribute_to_upgrade]}! Now gains ${self.opponent_level[attribute_to_upgrade]} money per turn", "opponent")
                
        self.update_status_display()

    def upgrade(self, attribute):
        # Implement upgrade logic
        upgrade_cost = self.player_upgrade_costs[attribute]
        
        if self.player_money >= upgrade_cost:
            self.player_money -= upgrade_cost
            self.player_level[attribute] += 1
            self.player_upgrade_costs[attribute] = int(upgrade_cost * 1.5)
            
            # Apply benefits of upgrade
            if attribute == "Health_Max":
                self.player_max_hp = 50 + (self.player_level[attribute] - 1) * 10
                self.player_hp = self.player_max_hp  # Heal to full on upgrade
                self.add_log(f"Upgraded Health to level {self.player_level[attribute]}! Max HP is now {self.player_max_hp}", "system")
            elif attribute == "Regen":
                self.add_log(f"Upgraded Regen to level {self.player_level[attribute]}! You now regenerate {self.player_level[attribute]} HP per turn", "system")
            elif attribute == "Money":
                self.add_log(f"Upgraded Money to level {self.player_level[attribute]}! You now gain ${self.player_level[attribute]} money per turn", "system")
                
            self.update_status_display()
        else:
            self.add_log(f"Not enough money to upgrade {attribute}! Need ${upgrade_cost}", "system")

    def victory(self):
        # Victory handling
        reward = 50 + (self.opponent_level["Health_Max"] + self.opponent_level["Regen"] + self.opponent_level["Money"]) * 10
        self.player_money += reward
        self.add_log(f"Victory! Received ${reward} reward!", "system")
        
        # Disable all skill buttons
        for child in self.winfo_children():
            if isinstance(child, ctk.CTkFrame):
                for grandchild in child.winfo_children():
                    if isinstance(grandchild, ctk.CTkButton):
                        grandchild.configure(state="disabled")
        
        # Show victory message
        victory_label = ctk.CTkLabel(self, text="VICTORY!", font=ctk.CTkFont(size=24, weight="bold"))
        victory_label.grid(row=1, column=1, pady=20)
        
        reset_btn = ctk.CTkButton(
            self, text="Start New Battle", command=self.reset_game)
        reset_btn.grid(row=2, column=1, pady=10)

    def defeat(self):
        # Defeat handling
        self.add_log("You were defeated! Better luck next time!", "system")
        
        # Disable all skill buttons
        for child in self.winfo_children():
            if isinstance(child, ctk.CTkFrame):
                for grandchild in child.winfo_children():
                    if isinstance(grandchild, ctk.CTkButton):
                        grandchild.configure(state="disabled")
        
        # Show defeat message
        defeat_label = ctk.CTkLabel(self, text="DEFEAT!", font=ctk.CTkFont(size=24, weight="bold"))
        defeat_label.grid(row=1, column=1, pady=20)
        
        reset_btn = ctk.CTkButton(
            self, text="Try Again", command=self.reset_game)
        reset_btn.grid(row=2, column=1, pady=10)

    def reset_game(self):
        # Reset game
        self.player_hp = 50
        self.player_max_hp = 50
        self.player_shield = 0
        self.player_money = 10
        self.critical_hits_left = 0
        self.critical_hits_chance = 0.1
        self.player_level = {"Health_Max": 1, "Regen": 1, "Money": 1}
        self.player_upgrade_costs = {"Health_Max": 10, "Regen": 15, "Money": 20}
        self.player_status = {}

        self.opponent_hp = 50
        self.opponent_max_hp = 50
        self.opponent_shield = 0
        self.opponent_money = 10
        self.opponent_critical_hits_left = 0
        self.opponent_critical_hits_chance = 0.1
        self.opponent_level = {"Health_Max": 1, "Regen": 1, "Money": 1}
        self.opponent_upgrade_costs = {"Health_Max": 10, "Regen": 15, "Money": 20}
        self.opponent_status = {}
        
        self.turn_count = 0

        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.insert("1.0", "=== GAME RESET ===\n")
        self.log_text.configure(state="disabled")

        # Re-enable all skill buttons
        for child in self.winfo_children():
            if isinstance(child, ctk.CTkFrame):
                for grandchild in child.winfo_children():
                    if isinstance(grandchild, ctk.CTkButton):
                        grandchild.configure(state="normal")
        
        # Remove victory/defeat message if exists
        for child in self.winfo_children():
            if isinstance(child, ctk.CTkLabel) and (child.cget("text") == "VICTORY!" or child.cget("text") == "DEFEAT!"):
                child.destroy()
                
        # Remove extra reset button if exists
        for child in self.winfo_children():
            if isinstance(child, ctk.CTkButton) and child.cget("text") in ["Start New Battle", "Try Again"]:
                child.destroy()

        self.update_status_display()
        self.add_log("New battle started!", "system")


if __name__ == "__main__":
    app = GameGUI()
    app.mainloop()