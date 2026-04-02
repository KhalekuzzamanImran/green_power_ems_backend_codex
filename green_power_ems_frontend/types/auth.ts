export type LoginPayload = {
  email: string;
  password: string;
  rememberMe: boolean;
};

export type TokenPair = {
  access: string;
  refresh: string;
};

export type ClientDashboard = {
  code: string;
  name: string;
  client_type: string;
  scope: string;
};

export type AccessibleClient = {
  id: string;
  site_name: string;
  code: string;
  client_type: string;
  dashboard_scope: string;
};

export type ClientBootstrapProfile = {
  id: string;
  username: string;
  first_name: string;
  last_name: string;
  email: string;
  role: "CLIENT";
  client_id: string | null;
  client_type: string | null;
  dashboard_scope: string | null;
  accessible_clients: AccessibleClient[];
  requires_client_selection: boolean;
  dashboard: ClientDashboard | null;
};

export type FirstWidgetDataset = {
  widget: {
    key: string;
    title: string;
    type: string;
    topic_codes: string[];
    value_key: string;
  };
  topics: Array<{
    topic_code: string;
    topic_name: string;
    topic_metadata: {
      display_type: string;
      value_key: string | null;
      unit: string | null;
      sample_payload: Record<string, unknown> | null;
    };
    points: Array<{
      recorded_at: string;
      payload: Record<string, unknown>;
      normalized_payload: {
        value_key: string | null;
        value: unknown;
        unit: string | null;
        payload: Record<string, unknown>;
      };
    }>;
    latest_payload: Record<string, unknown> | null;
    latest_normalized_payload: {
      value_key: string | null;
      value: unknown;
      unit: string | null;
      payload: Record<string, unknown>;
    };
  }>;
} | null;

export type ClientFrontendBootstrap = {
  client: {
    id: string;
    site_name: string;
    code: string;
    address: string;
    client_type: string;
    client_type_code: string;
    dashboard_scope: string;
    dashboard_scope_code: string;
    is_active: boolean;
    created_at: string;
    updated_at: string;
  };
  dashboard: ClientDashboard;
  dashboard_config: {
    dashboard_code: string;
    client: {
      id: string;
      site_name: string;
      code: string;
      client_type: string;
      dashboard_scope: string;
    };
    layout: string;
    widgets: Array<{
      key: string;
      title: string;
      type: string;
      topic_codes: string[];
      value_key: string;
    }>;
  };
  analytics: {
    cards: {
      device_count: number;
      active_topic_count: number;
      data_point_count: number;
      tracked_topic_codes: string[];
    };
    series: Array<{
      topic_code: string;
      topic_name: string;
      topic_metadata: {
        display_type: string;
        value_key: string | null;
        unit: string | null;
        sample_payload: Record<string, unknown> | null;
      };
      points: Array<{
        recorded_at: string;
        payload: Record<string, unknown>;
        normalized_payload: {
          value_key: string | null;
          value: unknown;
          unit: string | null;
          payload: Record<string, unknown>;
        };
      }>;
      latest_payload: Record<string, unknown> | null;
      latest_normalized_payload: {
        value_key: string | null;
        value: unknown;
        unit: string | null;
        payload: Record<string, unknown>;
      };
    }>;
  };
  first_widget_dataset: FirstWidgetDataset;
};
