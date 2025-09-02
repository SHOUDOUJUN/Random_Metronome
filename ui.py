import pygame
from pygame.locals import *
from config import *
from metronome import Metronome  # 添加这行导入

class InputBox:
    def __init__(self, x, y, w, h, text='', label=''):
        self.rect = pygame.Rect(x, y, w, h)
        self.color = WIDGET_COLOR
        self.text = text
        self.label = label
        self.txt_surface = pygame.font.SysFont('Arial', FONT_SMALL).render(text, True, TEXT_COLOR)
        self.active = False

    def handle_event(self, event):
        if event.type == MOUSEBUTTONDOWN:
            # If the user clicked on the input_box rect
            if self.rect.collidepoint(event.pos):
                # Toggle the active variable
                self.active = not self.active
            else:
                self.active = False
            # Change the current color of the input box
            self.color = ACCENT_COLOR if self.active else WIDGET_COLOR
        if event.type == KEYDOWN:
            if self.active:
                if event.key == K_RETURN:
                    self.active = False
                    self.color = WIDGET_COLOR
                elif event.key == K_BACKSPACE:
                    self.text = self.text[:-1]
                else:
                    # Only allow numeric input
                    if event.unicode.isdigit():
                        self.text += event.unicode
                # Re-render the text
                self.txt_surface = pygame.font.SysFont('Arial', FONT_SMALL).render(self.text, True, TEXT_COLOR)
        return self.text

    def update(self):
        # Resize the box if the text is too long
        width = max(100, self.txt_surface.get_width()+10)
        self.rect.w = width

    def draw(self, screen):
        # Draw the label
        font = pygame.font.SysFont('Arial', FONT_SMALL)
        label_surface = font.render(self.label, True, TEXT_COLOR)
        screen.blit(label_surface, (self.rect.x, self.rect.y - 25))
        
        # Draw the input box
        pygame.draw.rect(screen, self.color, self.rect, border_radius=5)
        screen.blit(self.txt_surface, (self.rect.x+5, self.rect.y+5))

class Button:
    def __init__(self, x, y, w, h, text, color):
        self.rect = pygame.Rect(x, y, w, h)
        self.color = color
        self.text = text
        self.font = pygame.font.SysFont('Arial', FONT_MEDIUM)

    def draw(self, screen):
        pygame.draw.rect(screen, self.color, self.rect, border_radius=5)
        text_surf = self.font.render(self.text, True, TEXT_COLOR)
        text_rect = text_surf.get_rect(center=self.rect.center)
        screen.blit(text_surf, text_rect)

    def is_clicked(self, pos):
        return self.rect.collidepoint(pos)

class MetronomeUI:
    def __init__(self, metronome):
        pygame.init()
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Random Metronome - Multiples of 10")
        
        self.metronome = metronome
        self.clock = pygame.time.Clock()
        
        # Create fonts
        self.font_large = pygame.font.SysFont('Arial', FONT_LARGE)
        self.font_medium = pygame.font.SysFont('Arial', FONT_MEDIUM)
        self.font_small = pygame.font.SysFont('Arial', FONT_SMALL)
        self.font_tiny = pygame.font.SysFont('Arial', FONT_TINY)
        
        # Create input boxes
        self.input_boxes = [
            InputBox(50, 350, 140, 32, str(DEFAULT_BPM), "Initial BPM (60-180)"),
            InputBox(250, 350, 140, 32, str(DEFAULT_MIN_INTERVAL), "Min Interval (s)"),
            InputBox(450, 350, 140, 32, str(DEFAULT_MAX_INTERVAL), "Max Interval (s)"),
            InputBox(650, 350, 140, 32, str(DEFAULT_WARNING_TIME), "Warning Time (s)")
        ]
        
        # Create buttons
        self.start_button = Button(50, 450, 120, 50, "Start", BUTTON_START_COLOR)
        self.stop_button = Button(190, 450, 120, 50, "Stop", BUTTON_STOP_COLOR)
        self.save_button = Button(330, 450, 120, 50, "Save", BUTTON_SAVE_COLOR)
        
        # Session record
        self.session_summary = None
        self.save_status = None
        self.save_timeout = 0
        
        # History record (loaded at startup)
        self.history_summary = Metronome.load_latest_session()  # 这里使用类名而不是实例
        
        # Apply initial values
        self.apply_settings()
    
    def apply_settings(self):
        # Apply values from input boxes to metronome
        self.metronome.set_min_interval(self.input_boxes[1].text)
        self.metronome.set_max_interval(self.input_boxes[2].text)
        self.metronome.set_warning_time(self.input_boxes[3].text)
    
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == QUIT:
                return False
                
            for box in self.input_boxes:
                box.handle_event(event)
                
            if event.type == MOUSEBUTTONDOWN:
                if self.start_button.is_clicked(event.pos):
                    self.apply_settings()
                    initial_bpm = int(self.input_boxes[0].text) if self.input_boxes[0].text.isdigit() else DEFAULT_BPM
                    self.metronome.start(initial_bpm)
                    self.session_summary = None
                    self.save_status = None
                elif self.stop_button.is_clicked(event.pos):
                    self.metronome.stop()
                    self.session_summary = self.metronome.get_session_summary()
                elif self.save_button.is_clicked(event.pos) and self.session_summary:
                    success = self.metronome.save_session()
                    self.save_status = "Saved successfully!" if success else "Save failed!"
                    self.save_timeout = 180  # Show message for 3 seconds (60 FPS * 3)
                    # Reload history after saving
                    self.history_summary = Metronome.load_latest_session()  # 这里使用类名而不是实例
        
        return True
    
    def draw(self):
        # Draw background
        self.screen.fill(BG_COLOR)
        
        # Draw title
        title = self.font_large.render("Random Metronome", True, TEXT_COLOR)
        self.screen.blit(title, (WINDOW_WIDTH // 2 - title.get_width() // 2, 30))
        
        # Draw subtitle
        subtitle = self.font_small.render("BPM values are multiples of 10 (60-180)", True, TEXT_COLOR)
        self.screen.blit(subtitle, (WINDOW_WIDTH // 2 - subtitle.get_width() // 2, 80))
        
        # Draw current status
        status_text = "Running" if self.metronome.is_running else "Stopped"
        status = self.font_medium.render(f"Status: {status_text}", True, TEXT_COLOR)
        self.screen.blit(status, (WINDOW_WIDTH // 2 - status.get_width() // 2, 120))
        
        # Draw current BPM
        current_bpm_text = self.font_large.render(f"Current BPM: {self.metronome.current_bpm}", True, ACCENT_COLOR)
        self.screen.blit(current_bpm_text, (WINDOW_WIDTH // 2 - current_bpm_text.get_width() // 2, 160))
        
        # Draw next BPM
        next_bpm_text = self.font_medium.render(f"Next BPM: {self.metronome.next_bpm}", True, TEXT_COLOR)
        self.screen.blit(next_bpm_text, (WINDOW_WIDTH // 2 - next_bpm_text.get_width() // 2, 220))
        
        # Draw change countdown
        if self.metronome.is_running and self.metronome.time_until_change > 0:
            countdown_text = self.font_medium.render(f"Change in: {int(self.metronome.time_until_change)} seconds", True, TEXT_COLOR)
            self.screen.blit(countdown_text, (WINDOW_WIDTH // 2 - countdown_text.get_width() // 2, 260))
        
        # Draw warning
        if self.metronome.warning_active:
            warning_text = self.font_large.render("Change Imminent!", True, WARNING_COLOR)
            self.screen.blit(warning_text, (WINDOW_WIDTH // 2 - warning_text.get_width() // 2, 310))
        
        # Draw visual beat
        self.draw_visual_beat()
        
        # Draw input boxes
        for box in self.input_boxes:
            box.draw(self.screen)
        
        # Draw buttons
        self.start_button.draw(self.screen)
        self.stop_button.draw(self.screen)
        
        # Only show save button if there's a session to save
        if self.session_summary:
            self.save_button.draw(self.screen)
        
        # Draw current interval settings
        interval_text = self.font_small.render(
            f"Change Interval: {self.metronome.min_interval}-{self.metronome.max_interval}s", 
            True, TEXT_COLOR
        )
        self.screen.blit(interval_text, (50, 520))
        
        # Draw BPM range info
        bpm_range_text = self.font_small.render(
            f"BPM Range: 60-180 (multiples of 10 only)", 
            True, TEXT_COLOR
        )
        self.screen.blit(bpm_range_text, (50, 550))
        
        # Draw session summary if available
        if self.session_summary:
            self.draw_session_summary()
        
        # Draw history summary if available
        if self.history_summary and not self.metronome.is_running:
            self.draw_history_summary()
        
        # Draw save status if available
        if self.save_status:
            save_status_text = self.font_small.render(self.save_status, True, ACCENT_COLOR)
            self.screen.blit(save_status_text, (WINDOW_WIDTH // 2 - save_status_text.get_width() // 2, 620))
            self.save_timeout -= 1
            if self.save_timeout <= 0:
                self.save_status = None
        
        pygame.display.flip()
    
    def draw_session_summary(self):
        """Draw the session summary at the bottom of the screen"""
        summary = self.session_summary
        
        # Draw session info box
        summary_rect = pygame.Rect(50, 580, WINDOW_WIDTH - 100, 60)
        pygame.draw.rect(self.screen, WIDGET_COLOR, summary_rect, border_radius=5)
        
        # Draw session info
        date_text = self.font_tiny.render(f"Date: {summary['date']}", True, TEXT_COLOR)
        self.screen.blit(date_text, (60, 590))
        
        start_text = self.font_tiny.render(f"Start: {summary['start_time']}", True, TEXT_COLOR)
        self.screen.blit(start_text, (60, 610))
        
        duration_text = self.font_tiny.render(f"Duration: {summary['duration_formatted']}", True, TEXT_COLOR)
        self.screen.blit(duration_text, (200, 590))
        
        changes_text = self.font_tiny.render(f"Changes: {summary['bpm_changes']}", True, TEXT_COLOR)
        self.screen.blit(changes_text, (200, 610))
        
        # Draw BPM sequence (truncated if too long)
        bpm_seq_text = ", ".join(map(str, summary['bpm_sequence'][-8:]))  # Show last 8 BPM values
        if len(summary['bpm_sequence']) > 8:
            bpm_seq_text = "..." + bpm_seq_text
        
        seq_text = self.font_tiny.render(f"BPMs: {bpm_seq_text}", True, TEXT_COLOR)
        self.screen.blit(seq_text, (350, 600))
    
    def draw_history_summary(self):
        """Draw the history summary at the top right of the screen"""
        history = self.history_summary
        
        # Draw history info box
        history_rect = pygame.Rect(WINDOW_WIDTH - 300, 10, 290, 80)
        pygame.draw.rect(self.screen, HISTORY_COLOR, history_rect, border_radius=5)
        
        # Draw history title
        history_title = self.font_tiny.render("Last Session:", True, TEXT_COLOR)
        self.screen.blit(history_title, (WINDOW_WIDTH - 290, 15))
        
        # Draw history info
        date_text = self.font_tiny.render(f"Date: {history['date']}", True, TEXT_COLOR)
        self.screen.blit(date_text, (WINDOW_WIDTH - 290, 35))
        
        duration_text = self.font_tiny.render(f"Duration: {history['duration_formatted']}", True, TEXT_COLOR)
        self.screen.blit(duration_text, (WINDOW_WIDTH - 290, 55))
        
        changes_text = self.font_tiny.render(f"Changes: {history['bpm_changes']}", True, TEXT_COLOR)
        self.screen.blit(changes_text, (WINDOW_WIDTH - 150, 35))
        
        # Draw BPM sequence (truncated if too long)
        bpm_seq_text = ", ".join(map(str, history['bpm_sequence'][-4:]))  # Show last 4 BPM values
        if len(history['bpm_sequence']) > 4:
            bpm_seq_text = "..." + bpm_seq_text
        
        seq_text = self.font_tiny.render(f"BPMs: {bpm_seq_text}", True, TEXT_COLOR)
        self.screen.blit(seq_text, (WINDOW_WIDTH - 150, 55))
    
    def draw_visual_beat(self):
        if self.metronome.visual_beat:
            # Draw pulse effect
            alpha = int(255 * (1 - self.metronome.visual_beat_radius / self.metronome.max_visual_radius))
            s = pygame.Surface((self.metronome.max_visual_radius * 2, self.metronome.max_visual_radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(s, (ACCENT_COLOR[0], ACCENT_COLOR[1], ACCENT_COLOR[2], alpha), 
                              (self.metronome.max_visual_radius, self.metronome.max_visual_radius), 
                              self.metronome.visual_beat_radius)
            self.screen.blit(s, (WINDOW_WIDTH // 2 - self.metronome.max_visual_radius, 
                               WINDOW_HEIGHT // 2 - self.metronome.max_visual_radius))
    
    def run(self):
        running = True
        while running:
            running = self.handle_events()
            self.metronome.update_visual_beat()
            self.draw()
            self.clock.tick(60)
        
        pygame.quit()