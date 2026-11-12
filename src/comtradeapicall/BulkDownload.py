import os
import shutil
import gzip
from pandas import json_normalize
import requests
import time


def bulkDownloadFile(
    subscription_key,
    directory,
    tradeDataType,
    typeCode,
    freqCode,
    clCode,
    period,
    reporterCode,
    decompress,
    publishedDateFrom=None,
    publishedDateTo=None,
    proxy_url=None,
):

    if tradeDataType == "TARIFFLINE":
        baseURLDataAvailability = (
            "https://comtradeapi.un.org/bulk/v1/getTariffline/"
            + typeCode
            + "/"
            + freqCode
            + "/"
            + clCode
        )
        prefixFile = "TARIFFLINE"
    elif tradeDataType == "FINALCLASSIC":
        baseURLDataAvailability = (
            "https://comtradeapi.un.org/bulk/v1/getClassic/"
            + typeCode
            + "/"
            + freqCode
            + "/"
            + clCode
        )
        prefixFile = "FINALCLASSIC"
    else:
        baseURLDataAvailability = (
            "https://comtradeapi.un.org/bulk/v1/get/"
            + typeCode
            + "/"
            + freqCode
            + "/"
            + clCode
        )
        prefixFile = "FINAL"

    PARAMS = dict(
        reportercode=reporterCode,
        period=period,
        publishedDateFrom=publishedDateFrom,
        publishedDateTo=publishedDateTo,
    )
    # add key
    PARAMS["subscription-key"] = subscription_key
    fields = dict(filter(lambda item: item[1] is not None, PARAMS.items()))
    session = requests.Session()
    if proxy_url:
        session.proxies = {"http": proxy_url, "https": proxy_url}
    try:
        resp = session.get(baseURLDataAvailability, params=fields, timeout=120)
        if resp.status_code != 200:
            print(resp.text)
        else:
            jsonResult = resp.json()
            if jsonResult["count"] == 0:
                print("No data available based on the selection criteria")
            else:
                # Results contain the required data
                df = json_normalize(jsonResult["data"])
                totalFiles = df[df.columns[0]].count()
                i = 0
                while i < totalFiles:
                    # prepare file name
                    if tradeDataType == "TARIFFLINE":
                        if df.timestamp[i] is None:
                            timestamp = "1900-01-01"
                        else:
                            timestamp = df.timestamp[i][:10]
                        fileName = (
                            "COMTRADE-"
                            + prefixFile
                            + "-"
                            + df.typeCode[i]
                            + df.freqCode[i]
                            + str(df.reporterCode[i]).zfill(3)
                            + str(df.period[i])
                            + df.classificationCode[i]
                            + "["
                            + timestamp
                            + "].gz"
                        )
                    else:
                        if df.publicationDate[i] is None:
                            publicationDate = "1900-01-01"
                        else:
                            publicationDate = df.publicationDate[i][:10]
                        fileName = (
                            "COMTRADE-"
                            + prefixFile
                            + "-"
                            + df.typeCode[i]
                            + df.freqCode[i]
                            + str(df.reporterCode[i]).zfill(3)
                            + str(df.period[i])
                            + df.classificationCode[i]
                            + "["
                            + publicationDate
                            + "].gz"
                        )
                    download_path = os.path.join(directory, fileName)
                    # download file
                    file_url = df.fileUrl[i]
                    PARAMS = dict()
                    PARAMS["subscription-key"] = subscription_key
                    fieldsFILE = dict(
                        filter(lambda item: item[1] is not None, PARAMS.items())
                    )
                    max_retries = 10
                    tentative = 0
                    while tentative < max_retries:
                        with session.get(
                            file_url, params=fieldsFILE, stream=True, timeout=120
                        ) as r:
                            if r.status_code == 200:
                                with open(download_path, "wb") as out:
                                    shutil.copyfileobj(r.raw, out)
                                    break
                            else:
                                print(
                                    f"Attempt to download {file_url} failed\nError HTTP {r.status_code}\nRetrying.."
                                )
                                tentative += 1
                                if tentative == max_retries:
                                    print(
                                        f"Failed to download {file_url} after {max_retries} attempts"
                                    )
                                    if r.status_code == 404:
                                        print(
                                            f"{file_url} not existing\nContinuing to download next files for {period}.."
                                        )
                                    else:
                                        r.raise_for_status()
                                else:
                                    time.sleep(60)
                    if r.status_code == 200:
                        print(fileName.replace(".gz", "") + " downloaded")
                        download_path_gunzip = download_path.replace(".gz", ".txt")
                        if decompress is True:
                            with gzip.open(download_path, "rb") as f_in:
                                with open(download_path_gunzip, "wb") as f_out:
                                    shutil.copyfileobj(f_in, f_out)
                            os.remove(download_path)
                    i = i + 1
                print("Total of " + str(i) + " file(s) downloaded")
    except requests.RequestException as err:
        print(f"Request error: {err}")
        raise


def bulkDownloadFinalFile(
    subscription_key,
    directory,
    typeCode,
    freqCode,
    clCode,
    period=None,
    reporterCode=None,
    decompress=False,
    publishedDateFrom=None,
    publishedDateTo=None,
):
    bulkDownloadFile(
        subscription_key,
        directory,
        "FINAL",
        typeCode,
        freqCode,
        clCode,
        period,
        reporterCode,
        decompress,
        publishedDateFrom,
        publishedDateTo,
    )


def bulkDownloadFinalClassicFile(
    subscription_key,
    directory,
    typeCode,
    freqCode,
    clCode,
    period=None,
    reporterCode=None,
    decompress=False,
    publishedDateFrom=None,
    publishedDateTo=None,
):
    bulkDownloadFile(
        subscription_key,
        directory,
        "FINALCLASSIC",
        typeCode,
        freqCode,
        clCode,
        period,
        reporterCode,
        decompress,
        publishedDateFrom,
        publishedDateTo,
    )


def bulkDownloadTarifflineFile(
    subscription_key,
    directory,
    typeCode,
    freqCode,
    clCode,
    period=None,
    reporterCode=None,
    decompress=False,
    publishedDateFrom=None,
    publishedDateTo=None,
):
    bulkDownloadFile(
        subscription_key,
        directory,
        "TARIFFLINE",
        typeCode,
        freqCode,
        clCode,
        period,
        reporterCode,
        decompress,
        publishedDateFrom,
        publishedDateTo,
    )


def bulkDownloadFinalFileDateRange(
    subscription_key,
    directory,
    typeCode,
    freqCode,
    clCode,
    period=None,
    reporterCode=None,
    decompress=False,
    publishedDateFrom=None,
    publishedDateTo=None,
):
    bulkDownloadFile(
        subscription_key,
        directory,
        "FINAL",
        typeCode,
        freqCode,
        clCode,
        period,
        reporterCode,
        decompress,
        publishedDateFrom,
        publishedDateTo,
    )


def bulkDownloadFinalClassicFileDateRange(
    subscription_key,
    directory,
    typeCode,
    freqCode,
    clCode,
    period=None,
    reporterCode=None,
    decompress=False,
    publishedDateFrom=None,
    publishedDateTo=None,
):
    bulkDownloadFile(
        subscription_key,
        directory,
        "FINALCLASSIC",
        typeCode,
        freqCode,
        clCode,
        period,
        reporterCode,
        decompress,
        publishedDateFrom,
        publishedDateTo,
    )


def bulkDownloadTarifflineFileDateRange(
    subscription_key,
    directory,
    typeCode,
    freqCode,
    clCode,
    period=None,
    reporterCode=None,
    decompress=False,
    publishedDateFrom=None,
    publishedDateTo=None,
):
    bulkDownloadFile(
        subscription_key,
        directory,
        "TARIFFLINE",
        typeCode,
        freqCode,
        clCode,
        period,
        reporterCode,
        decompress,
        publishedDateFrom,
        publishedDateTo,
    )
