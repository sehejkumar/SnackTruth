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

// Mock the data layer used by IngredientsPage
jest.mock("../services/ingredient", () => ({ __esModule: true, getIngredients: jest.fn() }));

const { getIngredients } = require("../services/ingredient");

import React from "react";
import { MemoryRouter } from "react-router-dom";
import { render, screen } from "@testing-library/react";
import IngredientsPage from "../pages/Models/IngredientsPage";


const mockIngredients = [
  { id: "i1", name: "Ingredient 1" },
  { id: "i2", name: "Ingredient 2" },
  { id: "i3", name: "Ingredient 3" },
  { id: "i4", name: "Ingredient 4" },
  { id: "i5", name: "Ingredient 5" },
];

const renderPage = () =>
  render(
    <MemoryRouter initialEntries={["/ingredients"]}>
      <IngredientsPage />
    </MemoryRouter>
  );

beforeEach(() => {
  jest.clearAllMocks();
  getIngredients.mockResolvedValue({
    items: mockIngredients,
    page_count: 1,
    count: mockIngredients.length,
  });
});


test("shows the 'Ingredients' heading and total number of instances", async () => {
  renderPage();
  expect(await screen.findByRole("heading", { name: /ingredients/i })).toBeInTheDocument();
  expect(await screen.findByTestId("total")).toHaveTextContent(String(mockIngredients.length));
});

test("has all ingredients and cards with names", async () => {
  renderPage();
  await screen.findByText("Ingredient 1"); 
  mockIngredients.forEach((i) => {
    expect(screen.getByText(i.name)).toBeInTheDocument();
  });

  const links = screen.getAllByRole("link");
  expect(links).toHaveLength(mockIngredients.length);
});

test("each ingredients has right link", async () => {
  renderPage();
  await screen.findByText("Ingredient 1");

  for (const i of mockIngredients) {

    const link = screen.getByRole("link", { name: new RegExp(`\\b${i.name}\\b`, "i") });
    expect(link).toHaveAttribute("href", `/ingredients/${i.id}`);

  }
});
