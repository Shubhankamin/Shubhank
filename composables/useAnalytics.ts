export const useAnalytics = () => {
  const { gtag } = useGtag();

  const trackEvent = (
    eventName: string,
    parameters: Record<string, any> = {},
  ) => {
    gtag("event", eventName, parameters);
  };

  const trackSectionView = (section: string) => {
    trackEvent("section_view", {
      section_name: section,
      page_path: window.location.pathname,
    });
  };

  const trackSectionNavigation = (section: string) => {
    trackEvent("section_navigation", {
      section_name: section,
      page_path: window.location.pathname,
    });
  };

  const trackProject = (
    action: "project_view" | "project_demo_click" | "project_github_click",
    projectName: string,
  ) => {
    trackEvent(action, {
      project_name: projectName,
    });
  };
  const trackProjectView = (projectName: string) => {
    trackEvent("project_view", {
      project_name: projectName,
    });
  };

  const trackProjectDemo = (projectName: string) => {
    trackEvent("project_demo_click", {
      project_name: projectName,
    });
  };

  const trackProjectGithub = (projectName: string) => {
    trackEvent("project_github_click", {
      project_name: projectName,
    });
  };

  const trackSocial = (platform: string) => {
    trackEvent("social_click", {
      platform,
    });
  };

  const trackResumeDownload = () => {
    trackEvent("resume_download", {
      file_name: "Shubhank Amin Resume",
    });
  };

  const trackLead = () => {
    trackEvent("generate_lead", {
      lead_source: "portfolio_contact_form",
    });
  };

  return {
    trackEvent,
    trackSectionView,
    trackSectionNavigation,
    trackProject,
    trackProjectView,
    trackProjectDemo,
    trackProjectGithub,
    trackSocial,
    trackResumeDownload,
    trackLead,
  };
};
