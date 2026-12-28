---
description: Get started with Extralit in less 10 minutes
---

# Quickstart
>:warning: This page is currently under construction. Please check back later for updates.

Extralit is a free, open-source, self-hosted tool. This means you need to deploy its UI to start using it. There are two main ways to deploy Extralit:

!!! huggingface "Deploy on the Hugging Face Hub"

    The **recommended choice to get started**. You can get up and running in under 5 minutes and don't need to maintain a server or run any commands.

    === "No-code"

    If you're just getting started with Extralit, first [login to your Hugging Face account](http://huggingface.co/login), then click the deploy button below:

    <div style="margin: 5px">
        <a href="https://huggingface.co/spaces/extralit/public-demo?duplicate=true" target="_blank">
            <img src="https://huggingface.co/datasets/huggingface/badges/raw/main/deploy-to-spaces-lg.svg" />
        </a>
    </div>

    You can use the default values following these steps:


    - You must fill out the following Space secrets fields:
      - `USERNAME` and `PASSWORD` that you'll sign in with your HF user with "owner" permissions. Leaving `USERNAME` blank will use your Hugging Face username.
      - `EXTRALIT_DATABASE_URL`: The URL of the PostgreSQL database where the data will be stored. If you leave it blank, the data will be lost when the Space restarts.
      - `EXTRALIT_STORAGE_URL`, `EXTRALIT_S3_ACCESS_KEY`, `EXTRALIT_S3_SECRET_KEY`: The S3 root (`https://<endpoint>/<bucket>[/prefix]`) where papers and data extraction artifacts will be stored. If you leave it blank, the data will be lost when the Space restarts.

    - These fields for Hugging Face Single-Sign-on are optional to set up, but
      - `OAUTH_CLIENT_ID` and `OAUTH_CLIENT_SECRET`: The Oauth.

    - Click Duplicate Space to build an Extralit instance 🚀.
    - Once you see the UI, [go to the Sign in into the UI section](#sign-in-into-the-extralit-ui). If you see the `Building` message for longer than 2-3 min refresh the page.

    === "Python SDK"

    If you want to deploy Extralit using the Python SDK, follow these steps:

    First, install Extralit:

    ```console
    pip install extralit
    ```

    Next, we can use the `Extralit.deploy_on_spaces` method, which will create a Space in [the Hugging Face Hub](https://huggingface.co/). This method will automatically do the following:

    - Deploy an Extralit Space on the Hugging Face Hub with [OAuth sign-in](#sign-in-into-the-extralit-ui) and a URL like `https://<your-username>-extralit.hf.space`, which takes around 2-3 minutes.
    - Create a default workspace called `extralit` with an owner called `<your-username>` and an Extralit token set to `api_key`.
    - Automatically return the authenticated Extralit client, which can directly be used to interact with your Extralit server.

    ```python
    import extralit as ex

    authenticated_client = ex.Extralit.deploy_on_spaces(api_key="<api_key>")
    ```

    !!! warning "Persistent storage"
        Without persistent storage **you will lose your data when the Space restarts**. Spaces get restarted due to maintenance, inactivity, and every time you change your Spaces settings. To keep your data, pass `space_volumes` with a [Hugging Face volume](https://huggingface.co/docs/huggingface_hub/guides/manage-spaces) mounted at `/data`.

!!! tip "Extralit API Key"
    Your Extralit API key can be found in the `My Settings` page of your Extralit Space. Take a look at the [sign in to the UI section](#sign-in-into-the-extralit-ui) to learn how to retrieve it.

!!! warning "Persistent storage `SMALL`"
    Not setting persistent storage to `SMALL` means that **you will loose your data when the Space restarts**. Spaces get restarted due to maintenance, inactivity, and every time you change your Spaces settings. If you want to **use the Space just for testing** you can use `FREE` temporarily.

If you want to deploy Extralit within a Hugging Face organization, setup a more stable Space, or understand the settings, [check out the HF Spaces settings guide](how-to-configure-argilla-on-huggingface.md).

!!! docker "Deploy with Docker"
     If you want to **run Extralit locally on your machine or a server**, or tune the server configuration, choose this option. To use this option, [check this guide](how-to-deploy-argilla-with-docker.md).

## Sign in into the Extralit UI
If everything went well, you should see the Extralit sign in page that looks like this:

![Focus view](../assets/images/getting_started/signin-hf-page.png){ width=100% height=100% }

!!! info "Building errors"
    If you get a build error, sometimes restarting the Space from the Settings page works, otherwise [check the HF Spaces settings guide](how-to-configure-argilla-on-huggingface.md).

In the sign in page:

1. Click on **Sign in with Hugging Face**.

2. **Authorize the application** and you will be logged in into Extralit as an `owner`.

!!! info "Unauthorized error"
    Sometimes, after authorizing you'll see an unauthorized error, and get redirected to the sign in page. Typically, clicking the Sign in button again will solve this issue.

Congrats! Your Extralit server is ready to start your first project using the Python SDK. You now have full rights to create datasets. Follow the instructions in the home page, or keep reading this guide if you want a more detailed explanation.

## Install the Python SDK

To manage workspaces and datasets in Extralit, you need to use the Extralit Python SDK. You can install it with pip as follows:

```console
pip install extralit
```

## Create your first dataset

The quickest way to start exploring the tool and create your first dataset is by importing an exiting one from the Hugging Face Hub.

To do this, log in to the Extralit UI and in the Home page click on "Import dataset from Hugging Face". You can choose one of the sample datasets or paste a repo id in the input. This will look something like `stanfordnlp/imdb`.

Extralit will automatically interpret the columns in the dataset to map them to Fields and Questions.

**Fields** include the data that you want feedback on, like text, chats, or images. If you want to exclude any of the Fields that Extralit identified for you, simply select the "No mapping" option.

**Questions** are the feedback you want to collect, like labels, ratings, rankings, or text. If Extralit identified questions in your dataset that you don't want, you can eliminate them. You can also add questions of your own.

![Screenshot of the dataset configuration page](../assets/images/getting_started/dataset_configurator.png)

Note that you will be able to modify some elements of the configuration of the dataset after it has been created from the Dataset Settings page e.g., the titles of fields and questions. Check all the settings you can modify in the [Update a dataset](../admin_guide/dataset.md#update-a-dataset) section.

When you're happy with the result, you'll need to give a name to your dataset, select a workspace and choose a split, if applicable. Then, Extralit will start importing the dataset in the background. Now you're all set up to start annotating!

!!! info "Importing long datasets"
    Extralit will only import the first 10k rows of a dataset. If your dataset is larger, you can import the rest of the records at any point using the Python SDK.

    To do that, open your dataset and copy the code snippet provided under "Import data". Now, open a Jupyter or Google Colab notebook and install extralit:

    ```python
    !pip install extralit
    ```
    Then, paste and run your code snippet. This will import the remaining records to your dataset.

## Install and connect the Python SDK

For getting started with Extralit and its SDK, we recommend to use Jupyter Notebook or Google Colab. You will need this to manage users, workspaces and datasets in Extralit.

In your notebook, you can install the Extralit SDK with pip as follows:

```python
!pip install extralit
```

To start interacting with your Extralit server, you need to instantiate a client with an API key and API URL:

- The `<api_key>` is in the `My Settings` page of your Extralit Space but make sure you are logged in with the `owner` account you used to create the Space.

- The `<api_url>` is the URL shown in your browser if it ends with `*.hf.space`.

```python
import extralit as ex

client = ex.client(
    api_url="<api_url>",
    api_key="<api_key>"
)
```

!!! info "You can't find your API URL"
    If you're using Spaces, sometimes the Extralit UI is embedded into the Hub UI so the URL of the browser won't match the API URL. In these scenarios, you have several options:

    1. In the Home page of Extralit, click on "Import from the SDK". You will find your API URL and key in the code snippet provided.
    2. Click on the three points menu at the top of the Space, select "Embed this Space", and open the direct URL.
    3. Use this pattern: `https://[your-owner-name]-[your_space_name].hf.space`.

To check that everything is running correctly, you can call `me`. This should return your user information:

```python
client.me
```

From here, you can manage all of your assets in Extralit, including updating the dataset we created earlier and adding advanced information, such as vectors, metadata or suggestions. To learn how to do this, check our [how to guides](../admin_guide/index.md).

## Export your dataset to the Hub

Once you've spent some time annotating your dataset in Extralit, you can upload it back to the Hugging Face Hub to share with others or version control it.

To do that, first follow the steps in the previous section to connect to your Extralit server using the SDK. Then, you can load your dataset and export it to the hub like this:

```python
dataset = client.datasets(name="my_dataset")

dataset.to_hub(repo_id="<my_org>/<my_dataset>")
```

For more info on exporting datasets to the Hub, read our guide on [exporting datasets](../admin_guide/import_export.md#export-to-hub).

## Next steps
- To learn how to create your datasets, workspace, and manage users, check the [how-to guides](../admin_guide/index.md).

- To learn Extralit with hands-on examples, check the [Tutorials section](../tutorials/index.md).

- To further configure your Extralit Space, check the [Hugging Face Spaces settings guide](how-to-configure-argilla-on-huggingface.md).
