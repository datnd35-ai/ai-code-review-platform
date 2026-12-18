import { ChangeDetectionStrategy, Component } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';

@Component({
  selector: 'app-settings-page',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './settings-page.component.html',
  styleUrl: './settings-page.component.css',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class SettingsPageComponent {
  activeSection = 'General';
  saved = false;
  sections = ['General', 'Review', 'AI Engine', 'Integrations', 'Security', 'Notifications'];
  workspaceName = 'AI Code Review';
  defaultBranch = 'main';
  reviewMode = 'Automatic + manual';
  maxConcurrentReviews = 3;
  includeDraftPrs = false;
  autoReviewOnPr = true;
  requireHumanApproval = true;
  redactSecrets = true;
  retainLogs = '30 days';
  language = 'English';
  timezone = 'Asia/Ho_Chi_Minh';
  selectSection(section: string): void { this.activeSection = section; this.saved = false; }
  save(): void { this.saved = true; }
}
