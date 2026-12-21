export interface Agent {
  question: {
    id: string;
    name: string;
  };

  agents: Array<string>;
}
