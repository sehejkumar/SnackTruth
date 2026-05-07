// Mock ModelPageLayout (no JSX, mock* locals)

jest.mock("../components/ModelPageLayout", () => {
  const React = require("react");
  const el = React.createElement;
  function MockModelPage(props) {
    const mockTitle = props.title;
    const mockTotalInstances = props.totalInstances;
    const mockChildren = props.children;
    return el(
      "div",
      null,
      el("h1", null, mockTitle),
      el("div", { "data-testid": "total" }, String(mockTotalInstances)),
      el("div", { "data-testid": "content" }, mockChildren)
    );
  }
  return { __esModule: true, default: MockModelPage };
});


jest.mock("../components/SortAndFilterPlaceholder", () => {
  const React = require("react");
  return { __esModule: true, default: () => React.createElement("div", { "data-testid": "filters" }, "filters") };
});


jest.mock("../components/Pagination", () => {
  const React = require("react");
  return { __esModule: true, default: () => React.createElement("div", { "data-testid": "pagination" }, "pagination") };
});

// Mock the data layer used by FoodsPage
jest.mock("../services/food", () => ({ __esModule: true, getFoods: jest.fn() }));

const { getFoods } = require("../services/food");

import React from "react";
import { MemoryRouter } from "react-router-dom";
import { render, screen } from "@testing-library/react";
import FoodsPage from "../pages/Models/FoodsPage";


const mockFoods = [
  { id: "f1", name: "Food 1" },
  { id: "f2", name: "Food 2" },
  { id: "f3", name: "Food 3" },
  { id: "f4", name: "Food 4" },
  { id: "f5", name: "Food 5" },
];
const mockApiResponse = {
  products: mockFoods,
  page_count: 1,
  count: mockFoods.length,
};

const renderPage = () =>
  render(
    <MemoryRouter initialEntries={["/foods"]}>
      <FoodsPage />
    </MemoryRouter>
  );

beforeEach(() => {
  jest.clearAllMocks();
  getFoods.mockResolvedValue(mockApiResponse);
});

test("shows the 'Foods' heading and total number of instances", async () => {
  renderPage();
  expect(await screen.findByRole("heading", { name: /foods/i })).toBeInTheDocument();
  expect(await screen.findByTestId("total")).toHaveTextContent(String(mockFoods.length));
});

test("has all foods and cards with names", async () => {
  renderPage();
  await screen.findByText("Food 1"); 
  mockFoods.forEach((f) => {
    expect(screen.getByText(f.name)).toBeInTheDocument();
  });

  const links = screen.getAllByRole("link");
  expect(links).toHaveLength(mockFoods.length);
});

test("each foods has right link", async () => {
  renderPage();
  await screen.findByText("Food 1");

  for (const f of mockFoods) {

    const link = screen.getByRole("link", { name: new RegExp(`\\b${f.name}\\b`, "i") });
    expect(link).toHaveAttribute("href", `/foods/${f.id}`);

  }
});
